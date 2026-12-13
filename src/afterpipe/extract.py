"""Coordinate adapter for the documented text-based Oberlin PDF layout."""

import re
from pathlib import Path
from typing import Any

import pdfplumber

SOURCE_URL = "https://cityofoberlin.com/wp-content/uploads/2025/03/2024-Lead-Service-Line-Inventory.pdf"
# The optional letter matters: 14 IDs on page 18 look like 24*1514A*2, and my first
# version silently dropped them because this pattern only allowed digits.
ID_PATTERN = re.compile(r"^\d{2}\*\d+[A-Z]?\*\d+$")
# Horizontal boundaries observed in the public Oberlin document, in PDF points.
COLUMNS = {
    "service_line_id": (0, 147),
    "street_number": (147, 179.65),
    "street_name": (179.65, 256.05),
    "city": (256.05, 292.8),
    "zip_code": (292.8, 317.05),
    "county": (317.05, 348.4),
    "system_material_raw": (348.4, 424.9),
    "previously_lead": (424.9, 461.65),
    "installation_date": (461.65, 504),
    "metered": (504, 536.55),
    "service_use": (536.55, 572.15),
    "service_size": (572.15, 615),
    "customer_material_raw": (615, 1000),
}


def _lines(words: list[dict[str, Any]], tolerance: float = 1.5) -> list[list[dict[str, Any]]]:
    """Group words into visual lines using their distance from the page top."""
    groups: list[dict[str, Any]] = []
    for word in sorted(words, key=lambda item: (item["top"], item["x0"])):
        if groups and abs(groups[-1]["top"] - word["top"]) <= tolerance:
            groups[-1]["words"].append(word)
        else:
            groups.append({"top": word["top"], "words": [word]})
    return [group["words"] for group in groups]


def _text_in_range(words: list[dict[str, Any]], left: float, right: float) -> str:
    selected = [word for word in words if left <= word["x0"] < right]
    return " ".join(word["text"].strip() for word in sorted(selected, key=lambda item: item["x0"])).strip()


def _row_from_line(words: list[dict[str, Any]], page_number: int, row_number: int, filename: str, source_url: str) -> dict[str, Any]:
    row: dict[str, Any] = {
        "source_filename": filename,
        "source_url": source_url,
        "source_page": page_number,
        "source_row": row_number,
    }
    for field, (left, right) in COLUMNS.items():
        row[field] = _text_in_range(words, left, right)
    row["service_line_id"] = row["service_line_id"].replace(" ", "")
    return row


def extract_oberlin_pdf(path: str | Path, source_url: str = SOURCE_URL) -> list[dict[str, Any]]:
    """Extract real rows; raise instead of returning a partial-looking empty CSV."""
    source = Path(path)
    records: list[dict[str, Any]] = []
    with pdfplumber.open(source) as document:
        for page_number, page in enumerate(document.pages, start=1):
            words = page.extract_words(keep_blank_chars=False, use_text_flow=False)
            row_number = 0
            for line in _lines(words):
                candidate = _text_in_range(line, 0, 147).replace(" ", "")
                if not ID_PATTERN.fullmatch(candidate):
                    if _text_in_range(line, 317.05, 348.4) == "Lorain":
                        raise ValueError(f"Unrecognized service-line ID on page {page_number}: {candidate!r}")
                    continue
                row_number += 1
                records.append(_row_from_line(line, page_number, row_number, source.name, source_url))
            if not row_number:
                raise ValueError(f"No Oberlin-style rows on page {page_number}. Check the layout and text layer.")
            page.close()
    if not records:
        raise ValueError("No pages with Oberlin inventory records.")
    return records
