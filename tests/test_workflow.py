import csv
import json
from copy import deepcopy

import pytest
import pypdfium2 as pdfium

from afterpipe.cli import main
from afterpipe.extract import extract_oberlin_pdf
from afterpipe.review import apply_review_file, prepare_records
from test_load import DATA
from test_review import real_rows


def write_sheet(path, records):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)


def read_sheet(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def test_two_review_passes_keep_both_notes_and_all_uncertainty(tmp_path):
    sample = str(DATA / "sample-rows.json")
    main(["--input", sample, "--output-dir", str(tmp_path)])
    decisions = read_sheet(tmp_path / "review_queue.csv")[:2]
    args = ["--input", sample]
    for number, row in enumerate(decisions, 1):
        row.update(review_status="reviewed", review_note="Test decision for the round trip.")
        path = tmp_path / f"pass-{number}.csv"
        write_sheet(path, [row])
        args += ["--review-file", str(path)]
    out = tmp_path / "reviewed"
    assert main(args + ["--output-dir", str(out)]) == 0
    manifest = json.loads((out / "run_manifest.json").read_text())
    assert (manifest["row_count"], manifest["reviewed_count"], manifest["unresolved_review_count"]) == (180, 2, 178)
    assert manifest["unknown_flag_count"] == 106
    assert manifest["input_kind"] == "json"
    first = read_sheet(out / "normalized_inventory.csv")[0]
    assert first["source_page_url"].endswith("#page=1")
    assert first["system_material_raw"] == "Unknown - Likely Lead"
    assert "galvanized_requires_history_review" in first["flags"]
    exception = read_sheet(out / "exceptions.csv")[0]
    assert exception["review_note"] == first["review_note"]


@pytest.mark.parametrize("failure", ["wrong ID", "wrong file", "duplicate", "guess lead", "guess unlikely", "blank note"])
def test_bad_second_decision_rejects_whole_sheet(tmp_path, failure):
    rows = prepare_records(real_rows()[:2])
    before = deepcopy(rows)
    records = [{k: row[k] for k in ("source_page", "source_row", "source_filename", "service_line_id", "system_material")} for row in rows]
    for row in records:
        row.update(review_status="reviewed", review_note="Test note")
    if failure == "wrong ID":
        records[1]["service_line_id"] = records[0]["service_line_id"]
    elif failure == "wrong file":
        records[1]["source_filename"] = "another.pdf"
    elif failure == "duplicate":
        records[1] = records[0]
    elif failure.startswith("guess"):
        records[1]["system_material"] = "lead" if failure == "guess lead" else "unknown_likely_non_lead"
    else:
        records[1]["review_note"] = ""
    path = tmp_path / "decision.csv"
    write_sheet(path, records)
    with pytest.raises(ValueError):
        apply_review_file(rows, path)
    assert rows == before


def test_same_page_and_row_in_two_documents_requires_identity(tmp_path):
    a, b = real_rows()[:2]
    b.update(source_page=a["source_page"], source_row=a["source_row"], source_filename="other.pdf")
    rows = prepare_records([a, b])
    decision = dict(source_page=1, source_row=1, review_status="reviewed", review_note="Test note")
    path = tmp_path / "review.csv"
    write_sheet(path, [decision])
    with pytest.raises(ValueError, match="unique"):
        apply_review_file(rows, path)
    write_sheet(path, [{**decision, "source_filename": b["source_filename"]}])
    apply_review_file(rows, path)
    assert [r["review_status"] for r in rows] == ["needs_review", "reviewed"]


def test_parser_rejects_partial_document_with_unreadable_page(tmp_path):
    path = tmp_path / "partial.pdf"
    with pdfium.PdfDocument(DATA / "oberlin-2024-inventory.pdf") as source:
        with pdfium.PdfDocument.new() as partial:
            partial.import_pages(source, pages=[0])
            partial.new_page(792, 612)
            partial.save(path)
    with pytest.raises(ValueError, match="page 2"):
        extract_oberlin_pdf(path)


def test_recognized_or_blank_source_cannot_be_overridden_with_a_guess(tmp_path):
    row = real_rows()[0]
    path = tmp_path / "edit.csv"
    for printed in ("Lead", "", "Galvanized"):
        row["customer_material_raw"] = printed
        rows = prepare_records([row])
        decision = dict(source_page=1, source_row=1, customer_material="non_lead", review_note="Test.")
        write_sheet(path, [decision])
        with pytest.raises(ValueError):
            apply_review_file(rows, path)
    decision["customer_material"] = "unknown"
    write_sheet(path, [decision])
    apply_review_file(rows, path)
    assert "galvanized_requires_history_review" in rows[0]["flags"]
