"""Read bundled JSON/CSV rows without changing their source text."""

import csv
import json
from pathlib import Path
from typing import Any


def _integer_provenance(row: dict[str, Any]) -> dict[str, Any]:
    cleaned = dict(row)
    for field in ("source_page", "source_row"):
        value = cleaned.get(field, "")
        if not str(value).strip().isdigit() or int(value) <= 0:
            raise ValueError(f"Each record needs a positive integer {field}.")
        cleaned[field] = int(value)
    return cleaned


def load_records(path: str | Path) -> list[dict[str, Any]]:
    """Load a JSON array or CSV of previously extracted public records."""
    source = Path(path)
    if source.suffix.lower() == ".json":
        data = json.loads(source.read_text(encoding="utf-8"))
        if not isinstance(data, list) or not all(isinstance(row, dict) for row in data):
            raise ValueError("Input must be a JSON array of row objects.")
        return [_integer_provenance(row) for row in data]
    if source.suffix.lower() == ".csv":
        with source.open(newline="", encoding="utf-8-sig") as handle:
            return [_integer_provenance(row) for row in csv.DictReader(handle)]
    raise ValueError("Row input must be .json or .csv; use a .pdf for extraction.")
