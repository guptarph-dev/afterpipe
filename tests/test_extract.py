import hashlib
import json
from itertools import groupby

from afterpipe.extract import extract_oberlin_pdf
from test_load import DATA


def test_extracts_real_pdf_against_independent_page_checks():
    reference = json.loads((DATA / "page-checks.json").read_text())
    pdf = DATA / "oberlin-2024-inventory.pdf"
    assert hashlib.sha256(pdf.read_bytes()).hexdigest() == reference["source_pdf_sha256"]
    rows = extract_oberlin_pdf(pdf)
    browser_snapshot = json.loads((DATA / "full-extracted-rows.json").read_text())
    assert len(rows) == len(browser_snapshot) == 2223
    for actual, browser_row in zip(rows, browser_snapshot):
        assert {field: browser_row[field] for field in actual} == actual
    pages = []
    for page, page_rows in groupby(rows, key=lambda row: row["source_page"]):
        records = []
        for index, row in enumerate(page_rows, 1):
            assert row["source_row"] == index
            address = f"{row['street_number']} {row['street_name']}"
            records.append("\t".join([row["service_line_id"], address, row["zip_code"],
                                      row["system_material_raw"], row["customer_material_raw"]]))
        digest = hashlib.sha256("\n".join(records).encode()).hexdigest()
        pages.append({"page": page, "rows": len(records), "sha256": digest})
    assert pages == reference["pages"]
    first_five = json.loads((DATA / "ground-truth-first5.json").read_text())["rows"]
    for row, expected in zip(rows, first_five):
        assert {field: row[field] for field in expected} == expected
    page18 = [row for row in rows if row["source_page"] == 18]
    assert page18[10]["service_line_id"] == "24*1514A*2"
    assert page18[-1]["service_line_id"] == "25*1514O*2"
