from afterpipe.review import prepare_records
from test_review import real_rows


def test_reported_overall_contradiction_is_flagged_not_rewritten():
    records = real_rows()[:1]
    records[0]["overall_classification_raw"] = "Non-Lead"
    rows = prepare_records(records)
    assert rows[0]["overall_classification_raw"] == "Non-Lead"
    assert rows[0]["overall_classification"] == "unknown"
    assert "classification_mismatch" in rows[0]["flags"]
