import copy
import csv

import pytest

from afterpipe.load import load_records
from afterpipe.review import apply_review_file, prepare_records
from test_load import DATA


def real_rows():
    return load_records(DATA / "sample-rows.json")


def test_real_sample_normalizes_and_flags_unknowns():
    rows = prepare_records(real_rows())
    assert len(rows) == 180
    assert rows[0]["overall_classification"] == "unknown"
    assert rows[0]["system_material"] == "unknown_likely_lead"
    assert rows[0]["customer_material"] == "galvanized_requires_review"
    assert "unknown_material_preserved" in rows[0]["flags"]
    assert sum("unknown_material_preserved" in row["flags"] for row in rows) == 106
    assert all(row["review_status"] == "needs_review" for row in rows)


def test_validation_flags_missing_duplicate_and_unmapped_values():
    source = real_rows()[:2]
    source[1]["service_line_id"] = source[0]["service_line_id"]
    source[0]["street_name"] = ""
    source[1]["customer_material_raw"] = "mystery alloy"
    rows = prepare_records(source)
    assert "incomplete_location" in rows[0]["flags"]
    assert "duplicate_service_line_id" in rows[0]["flags"]
    assert "duplicate_service_line_id" in rows[1]["flags"]
    assert "unsupported_material_label" in rows[1]["flags"]
    assert rows[1]["overall_classification"] == "unknown"


def test_human_review_cannot_turn_raw_unknown_into_non_lead(tmp_path):
    review = tmp_path / "review.csv"
    with review.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["source_page", "source_row", "system_material", "review_status", "review_note"])
        writer.writeheader()
        writer.writerow({"source_page": 1, "source_row": 1, "system_material": "non_lead", "review_status": "reviewed", "review_note": "test"})
    rows = prepare_records(real_rows())
    with pytest.raises(ValueError, match="unknown"):
        apply_review_file(rows, review)


def test_human_review_updates_note_and_status_without_erasing_provenance(tmp_path):
    review = tmp_path / "review.csv"
    with review.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["source_page", "source_row", "review_status", "review_note"])
        writer.writeheader()
        writer.writerow({"source_page": 1, "source_row": 1, "review_status": "reviewed", "review_note": "Checked page 1."})
    rows = prepare_records(real_rows())
    apply_review_file(rows, review)
    assert rows[0]["review_status"] == "reviewed"
    assert rows[0]["review_note"] == "Checked page 1."
    assert rows[0]["source_page"] == 1
    assert rows[0]["system_material_raw"] == "Unknown - Likely Lead"
    assert rows[0]["overall_classification"] == "unknown"
