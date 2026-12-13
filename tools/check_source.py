"""Rebuild the independent page checks using Poppler's pdftotext -layout."""

import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data" / "oberlin-2024-inventory.pdf"
CHECKS = ROOT / "data" / "page-checks.json"
LOCATION = re.compile(r"\s+Oberlin\s+(\d{5})\s+Lorain\s+")
MATERIAL = re.compile(r"Unknown - (?:Likely|Unlikely) Lead|Non-Lead - (?:Copper|Plastic|Other)|Galvanized|\bLead\b")


def fingerprint(records):
    text = "\n".join("\t".join(record) for record in records)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def page_checks():
    text = subprocess.check_output(["pdftotext", "-layout", str(PDF), "-"], encoding="utf-8")
    checks = []
    for number, page in enumerate(text.rstrip("\f\n").split("\f"), 1):
        records = []
        for line in page.splitlines():
            location = LOCATION.search(line)
            if not location:
                continue
            # Count by the city/ZIP/county cells, independently of either parser's ID pattern.
            line_id, address = line[:location.start()].strip().split(maxsplit=1)
            system, customer = MATERIAL.findall(" ".join(line[location.end():].split()))
            records.append([line_id, " ".join(address.split()), location[1], system, customer])
        checks.append({"page": number, "rows": len(records), "sha256": fingerprint(records)})
    return {"source_pdf_sha256": hashlib.sha256(PDF.read_bytes()).hexdigest(), "pages": checks}


if __name__ == "__main__":
    expected = json.loads(CHECKS.read_text(encoding="utf-8"))
    actual = page_checks()
    if actual != expected:
        raise SystemExit("Page evidence differs. Inspect the source before updating any expected value.")
    print(f"Poppler matched {sum(p['rows'] for p in actual['pages'])} records on {len(actual['pages'])} pages.")
