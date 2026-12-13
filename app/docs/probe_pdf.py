"""Inspect one page of the bundled document using the optional Playwright driver."""

import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--page", type=int, default=1)
args = parser.parse_args()
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(args=["--allow-file-access-from-files"])
    page = browser.new_page()
    page.goto((ROOT / "docs" / "probe.html").as_uri())
    page.locator("#f").set_input_files(ROOT / "data" / "oberlin-2024-inventory.pdf")
    result = page.evaluate("number => window.probe(document.querySelector('#f').files[0], number)", args.page)
    print(json.dumps(result, indent=2))
    browser.close()
