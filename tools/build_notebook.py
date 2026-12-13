"""Bundle the package and three original PDF pages for an independent notebook run."""

import base64
import gzip
import hashlib
import io
import json
from pathlib import Path

import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data" / "oberlin-2024-inventory.pdf"
assert hashlib.sha256(PDF.read_bytes()).hexdigest() == "35c859627a7b590d2641688641be4ce53593076e92949ff118883f854c26c8cf"
with pdfium.PdfDocument(PDF) as original, pdfium.PdfDocument.new() as excerpt:
    excerpt.import_pages(original, pages=[0, 1, 2])
    stream = io.BytesIO()
    excerpt.save(stream)
encoded = base64.b64encode(gzip.compress(stream.getvalue(), mtime=0)).decode()
cells = []


def md(text):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": text.strip()})


def code(text, folded=False):
    metadata = {"collapsed": True, "cellView": "form"} if folded else {}
    cells.append({"cell_type": "code", "metadata": metadata, "source": text.strip() + "\n",
                  "outputs": [], "execution_count": None})


md("""# AfterPipe | Check one line in Oberlin’s inventory

The first row on North Cedar Street has two answers. The city side says “Unknown - Likely Lead.” The customer side says “Galvanized.” I wanted to keep both words intact when someone took this row out of the PDF.

**Run all cells.** This notebook opens the first three pages of the city's actual 2024 PDF. It reads their text, makes a review sheet, applies one clearly marked example decision and writes the four exports. The PDF excerpt travels inside the notebook. [Original city inventory](https://cityofoberlin.com/wp-content/uploads/2025/03/2024-Lead-Service-Line-Inventory.pdf#page=1)""")
md("## Set up the reader\nThe installation cell supplies the dependencies in a fresh Colab runtime. The following setup cells contain the same Python files as the repository.")
code('%pip install -q "pdfplumber>=0.11,<1" "pandas>=2.2,<3"')
code("from pathlib import Path\nimport sys\nPath('src/afterpipe').mkdir(parents=True, exist_ok=True)\nsys.path.insert(0, str(Path('src').resolve()))")
for path in sorted((ROOT / "src" / "afterpipe").glob("*.py")):
    code("%%writefile src/afterpipe/" + path.name + "\n" + path.read_text(), folded=True)
code("#@title Unpack pages 1–3 from the original city PDF\nimport base64, gzip\nsource = Path('oberlin-pages-1-3.pdf')\nsource.write_bytes(gzip.decompress(base64.b64decode(\n'" + encoded + "'\n)))\nprint('Ready:', source.name)", folded=True)
md("## Read the PDF\nEach row keeps its page and its position among the records on that page. Page 1 starts with three template examples. The first data row comes immediately after them.")
code("""import csv
import json
import pandas as pd
from afterpipe import extract_oberlin_pdf, prepare_records, export_bundle, apply_review_file

rows = prepare_records(extract_oberlin_pdf(source))
unknowns = [row for row in rows if "unknown_material_preserved" in row["flags"]]
assert len(rows) == 180 and len(unknowns) == 106
print(f"{len(rows)} records on three pages; {len(unknowns)} have an unknown side.")
columns = ["source_page", "source_row", "street_number", "street_name", "system_material_raw", "customer_material_raw"]
pd.DataFrame(rows)[columns].head(5)""")
md("""## Read the first row against the page

The crop below starts at the first data row. Read across from the street number to the last material column. The history column between the two sides answers a different question.

![Original PDF rows from page 1](attachment:first-rows.png)""")
cells[-1]["attachments"] = {"first-rows.png": {"image/png": base64.b64encode((ROOT / "docs" / "source-first-rows.png").read_bytes()).decode()}}
md("""## Record one example decision

The note below is a reproducible example. A reviewer can replace it after reading the source. The review queue carries the original labels and line ID so a stale sheet cannot silently attach the note to another record.""")
code("""initial = export_bundle(rows, "afterpipe_before_review", source_path=source)
with initial["review_queue"].open(encoding="utf-8-sig", newline="") as file:
    decision = next(csv.DictReader(file))
decision["review_status"] = "reviewed"
decision["review_note"] = "Notebook example: page 1, row 1 reports Unknown - Likely Lead and Galvanized."
with Path("example-review.csv").open("w", encoding="utf-8", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=decision.keys())
    writer.writeheader()
    writer.writerow(decision)
apply_review_file(rows, "example-review.csv")
pd.DataFrame([rows[0]])[["source_page", "source_row", "review_status", "overall_classification", "flags"]]""")
md("## Open the exports\nThe queue now has one fewer transcription to check. The inventory still includes that line and the exceptions file still carries its unknown flag.")
code("""paths = export_bundle(rows, "afterpipe_output", source_path=source)
manifest = json.loads(paths["manifest"].read_text())
assert (manifest["row_count"], manifest["reviewed_count"], manifest["unresolved_review_count"]) == (180, 1, 179)
assert manifest["unknown_flag_count"] == 106
for name, path in paths.items():
    print(name, path)
print("Records:", manifest["row_count"], "| Reviewed:", manifest["reviewed_count"],
      "| Awaiting review:", manifest["unresolved_review_count"], "| With an unknown side:", manifest["unknown_flag_count"])
with paths["inventory"].open(encoding="utf-8-sig", newline="") as file:
    receipt = next(csv.DictReader(file))
print(receipt["source_page_url"])
print(receipt["review_note"])""")
md("""## Where the evidence stops

These are three pages from one dated inventory. A checked row records what the document says. Field inspections and water testing require separate evidence. My next check would be to give a reader a different flagged row and see whether they can trace the exported note back to the right page unaided. The repository includes the original 33-page PDF and tests that compare both material labels against an independent text reading on every page.""")
notebook = {"cells": cells, "metadata": {"colab": {"name": "afterpipe.ipynb"},
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 0}
(ROOT / "notebooks" / "afterpipe.ipynb").write_text(json.dumps(notebook, ensure_ascii=False, indent=1) + "\n")
