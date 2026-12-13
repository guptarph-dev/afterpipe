import csv
import json

from afterpipe.export import export_bundle
from afterpipe.review import prepare_records
from test_review import real_rows


def test_exports_real_rows_exceptions_review_queue_and_manifest(tmp_path):
    rows = prepare_records(real_rows())
    result = export_bundle(rows, tmp_path, source_path=None)
    assert set(result) == {"inventory", "exceptions", "review_queue", "manifest"}
    with result["inventory"].open(newline="", encoding="utf-8-sig") as handle:
        inventory = list(csv.DictReader(handle))
    with result["exceptions"].open(newline="", encoding="utf-8-sig") as handle:
        exceptions = list(csv.DictReader(handle))
    with result["review_queue"].open(newline="", encoding="utf-8-sig") as handle:
        queue = list(csv.DictReader(handle))
    manifest = json.loads(result["manifest"].read_text(encoding="utf-8"))
    assert len(inventory) == 180
    assert len(queue) == 180
    assert sum("unknown_material_preserved" in row["flags"] for row in rows) == 106
    assert len(exceptions) == sum(len(row["flags"]) for row in rows)
    assert inventory[0]["source_page"] == "1"
    assert inventory[0]["source_row"] == "1"
    assert inventory[0]["system_material_raw"] == "Unknown - Likely Lead"
    assert manifest["row_count"] == 180
    assert manifest["unknown_flag_count"] == 106
    assert manifest["safety_claim"] is False
