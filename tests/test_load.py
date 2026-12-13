from pathlib import Path

import pytest

from afterpipe.load import load_records

DATA = Path(__file__).resolve().parents[1] / "data"


def test_loads_real_bundled_sample_with_provenance():
    rows = load_records(DATA / "sample-rows.json")
    assert len(rows) == 180
    first = rows[0]
    assert first["service_line_id"] == "11*00100*6"
    assert first["source_page"] == 1
    assert first["source_row"] == 1
    assert first["source_url"].startswith("https://cityofoberlin.com/")


def test_rejects_non_list_json(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text('{"rows": []}', encoding="utf-8")
    with pytest.raises(ValueError, match="JSON array"):
        load_records(path)
