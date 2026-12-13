"""Keep the printed record and the reviewer's decision together."""

import csv
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .normalize import derive_classification, normalize_material

ALLOWED_MATERIALS = {
    "lead", "non_lead", "unknown", "unknown_likely_lead",
    "unknown_likely_non_lead", "galvanized_requires_review", "unmapped",
}
ALLOWED_STATUSES = {"needs_review", "not_reviewed", "reviewed"}
IDENTITY_FIELDS = ("source_filename", "source_url", "service_line_id",
                   "system_material_raw", "customer_material_raw")


def _refresh(row, duplicate):
    system, customer = row["system_material"], row["customer_material"]
    overall = derive_classification(system, customer)
    row["overall_classification"] = overall
    flags = []
    if not row.get("service_line_id"):
        flags.append("missing_service_line_id")
    if not row.get("street_number") or not row.get("street_name"):
        flags.append("incomplete_location")
    if not row.get("system_material_raw"):
        flags.append("missing_system_material")
    if not row.get("customer_material_raw"):
        flags.append("missing_customer_material")
    if duplicate:
        flags.append("duplicate_service_line_id")
    if "unmapped" in (system, customer):
        flags.append("unsupported_material_label")
    if any(side.startswith("unknown") for side in (system, customer)):
        flags.append("unknown_material_preserved")
    if "galvanized_requires_review" in (system, customer) or any(
        normalize_material(row.get(f"{side}_material_raw")) == "galvanized_requires_review"
        for side in ("system", "customer")
    ):
        flags.append("galvanized_requires_history_review")
    reported = str(row.get("overall_classification_raw") or "").strip()
    if reported:
        material = normalize_material(reported)
        if derive_classification(material, material) != overall or material == "unmapped":
            flags.append("classification_mismatch")
    row["flags"] = flags


def prepare_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = [dict(row) for row in records]
    counts = Counter(row.get("service_line_id") for row in rows)
    for row in rows:
        for side in ("system", "customer"):
            row[f"{side}_material"] = normalize_material(row.get(f"{side}_material_raw"))
        row["review_status"] = "needs_review"
        row["review_note"] = ""
        _refresh(row, bool(row.get("service_line_id") and counts[row["service_line_id"]] > 1))
    return rows


def _location(row):
    try:
        key = (int(row["source_page"]), int(row["source_row"]))
        if min(key) > 0:
            return key
    except (KeyError, ValueError, TypeError):
        pass
    raise ValueError("Review needs a positive source_page and source_row.")


def apply_review_file(rows: list[dict[str, Any]], path: str | Path) -> None:
    """Validate the whole sheet before changing any row."""
    locations = defaultdict(list)
    for index, row in enumerate(rows):
        locations[_location(row)].append(index)

    changes = {}
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not {"source_page", "source_row"}.issubset(reader.fieldnames or []):
            raise ValueError("Review CSV needs source_page and source_row columns.")
        for decision in reader:
            key = _location(decision)
            # Older sheets only have page and row. Those must identify exactly one record.
            matches = [i for i in locations[key] if all(
                field not in decision or decision[field] == str(rows[i].get(field) or "")
                for field in IDENTITY_FIELDS
            )]
            if len(matches) != 1:
                raise ValueError(f"Review at page {key[0]}, row {key[1]} has no unique matching source record.")
            index = matches[0]
            if index in changes:
                raise ValueError(f"Duplicate decision for page {key[0]}, row {key[1]}.")
            row = rows[index].copy()
            note = (decision.get("review_note", row["review_note"]) or "").strip()
            for side in ("system", "customer"):
                field = f"{side}_material"
                proposed = (decision.get(field) or "").strip()
                if not proposed or proposed == row[field]:
                    continue
                if proposed not in ALLOWED_MATERIALS:
                    raise ValueError(f"Unsupported normalized material: {proposed}")
                raw = row.get(f"{field}_raw")
                original = normalize_material(raw)
                if original != "unmapped" or not str(raw or "").strip():
                    if proposed not in {original, "unknown"}:
                        raise ValueError(f"Keep the printed {original} on the {side} side, or mark it unknown.")
                if not note:
                    raise ValueError("Explain a mapping change in review_note.")
                row[field] = proposed
            status = (decision.get("review_status") or row["review_status"]).strip()
            if status not in ALLOWED_STATUSES:
                raise ValueError(f"Unsupported review status: {status}")
            if status == "reviewed" and not note:
                raise ValueError("Record what you checked in review_note.")
            row["review_status"], row["review_note"] = status, note
            _refresh(row, "duplicate_service_line_id" in row["flags"])
            changes[index] = row
    for index, row in changes.items():
        rows[index].update(row)
