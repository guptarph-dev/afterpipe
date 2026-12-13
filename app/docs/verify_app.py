"""Optional interactive smoke test. Requires Playwright and its Chromium build."""

import csv
import json
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

APP = Path(__file__).resolve().parents[1]

with sync_playwright() as playwright, tempfile.TemporaryDirectory() as output:
    browser = playwright.chromium.launch(args=["--allow-file-access-from-files"])
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto((APP / "index.html").as_uri())
    page.locator("#sample-btn").click()
    assert page.locator("#stat-total").inner_text() == "180"
    page.locator("#rows button").first.click()
    assert page.locator("#system-raw").inner_text() == "Unknown - Likely Lead"
    assert page.locator("#system-normalized option[value='non_lead']").count() == 0
    page.locator("#save-review").click()
    assert page.locator("#decision-status").inner_text()
    page.locator("#review-note").fill("Browser test: compared both page-1 labels.")
    page.locator("#save-review").click()
    assert page.locator("#stat-review").inner_text() == "179"
    assert page.locator("#stat-unknown").inner_text() == "106"
    page.locator("#pdf-file").set_input_files({"name": "invalid.pdf", "mimeType": "application/pdf", "buffer": b"no PDF"})
    page.wait_for_function("document.querySelector('#parse-status').textContent.startsWith('Could not read')")
    assert page.locator("#stat-reviewed").inner_text() == "1"
    page.locator("#search").fill("11*00100*6")
    assert page.locator("#rows tr").count() == 1
    page.locator("#export-next").click()
    for button, count in [("csv", 180), ("queue", 179), ("exceptions", 110)]:
        with page.expect_download() as download:
            page.locator("#" + button + "-btn").click()
        path = Path(output) / (button + ".csv")
        download.value.save_as(path)
        with path.open(encoding="utf-8-sig", newline="") as file:
            assert len(list(csv.DictReader(file))) == count
    with page.expect_download() as download:
        page.locator("#manifest-btn").click()
    path = Path(output) / "manifest.json"
    download.value.save_as(path)
    assert json.loads(path.read_text())["reviewed_count"] == 1
    page.locator("#new-btn").click()
    page.locator("#pdf-file").set_input_files(APP / "data" / "oberlin-2024-inventory.pdf")
    page.wait_for_function("document.querySelector('#stat-total').textContent === '2,223'", timeout=120000)
    page.locator("#search").fill("24*1514A*2")
    page.locator("#rows button").first.click()
    assert "data row 11" in page.locator("#dialog-source").inner_text()
    page.locator("#source-preview canvas").wait_for()
    assert not errors, errors
    browser.close()
print("PASS: sample, review, filtered exports, full local PDF and original row preview")
