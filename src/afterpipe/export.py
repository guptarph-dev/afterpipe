"""CSV and manifest exports with source-page provenance intact."""

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urldefrag, urlsplit

PARSER_VERSION = "oberlin-pdfplumber-v1.1.0"
INVENTORY_COLUMNS = [
    "service_line_id", "street_number", "street_name", "city", "zip_code", "county",
    "system_material_raw", "system_material", "previously_lead", "installation_date",
    "metered", "service_use", "service_size", "customer_material_raw", "customer_material",
    "overall_classification", "overall_classification_raw", "review_status", "review_note", "flags",
    "source_filename", "source_page", "source_row", "source_url", "source_page_url",
]
EXCEPTION_COLUMNS = [
    "service_line_id", "flag", "system_material_raw", "customer_material_raw",
    "review_status", "review_note", "source_filename", "source_page", "source_row", "source_url", "source_page_url",
]
REVIEW_COLUMNS = [
    "source_filename", "source_page", "source_row", "service_line_id", "street_number", "street_name",
    "system_material_raw", "system_material", "customer_material_raw", "customer_material",
    "overall_classification", "flags", "review_status", "review_note", "source_url", "source_page_url",
]


def _write_csv(path: Path, rows: list[dict[str, Any]], columns: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for original in rows:
            row = dict(original)
            url = str(row.get("source_url") or "")
            if urlsplit(url).scheme in {"http", "https"} and row.get("source_page"):
                row["source_page_url"] = f"{urldefrag(url).url}#page={row['source_page']}"
            if isinstance(row.get("flags"), list):
                row["flags"] = ";".join(row["flags"])
            writer.writerow(row)


def export_bundle(rows: list[dict[str, Any]], output_dir: str | Path, source_path: str | Path | None = None) -> dict[str, Path]:
    """Write all rows, one row per flag, a human review sheet, and a manifest."""
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    paths = {
        "inventory": destination / "normalized_inventory.csv",
        "exceptions": destination / "exceptions.csv",
        "review_queue": destination / "review_queue.csv",
        "manifest": destination / "run_manifest.json",
    }
    digest = hashlib.sha256(Path(source_path).read_bytes()).hexdigest() if source_path else "unknown"
    _write_csv(paths["inventory"], rows, INVENTORY_COLUMNS)
    exceptions = [
        {**row, "flag": flag}
        for row in rows
        for flag in row.get("flags", [])
    ]
    _write_csv(paths["exceptions"], exceptions, EXCEPTION_COLUMNS)
    unresolved = [row for row in rows if row.get("review_status") != "reviewed"]
    _write_csv(paths["review_queue"], unresolved, REVIEW_COLUMNS)
    manifest = {
        "parser_version": PARSER_VERSION if source_path and Path(source_path).suffix.lower() == ".pdf" else "afterpipe-row-loader-v1.1.0",
        "input_sha256": digest,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "row_count": len(rows),
        "exception_count": len(exceptions),
        "unresolved_review_count": len(unresolved),
        "unknown_flag_count": sum("unknown_material_preserved" in row.get("flags", []) for row in rows),
        "source_sha256": digest,
        "input_filename": Path(source_path).name if source_path else None,
        "input_kind": Path(source_path).suffix.lower().lstrip(".") if source_path else None,
        "reviewed_count": len(rows) - len(unresolved),
        "source_urls": sorted({str(row.get("source_url", "")) for row in rows if row.get("source_url")}),
        "unknown_is_non_lead": False,
        "safety_claim": False,
        "limits": "Reported source labels only; no material prediction, safety, compliance, or pipe-condition conclusion.",
    }
    paths["manifest"].write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return paths
