# Reproduce the checks

Run these commands from `repo/`. The December 13, 2026 local run used Python 3.13.5, pdfplumber 0.11.11, pandas 2.3.3, pytest 9.2.0 and Poppler 25.03.0.

| Check | Observed result |
| --- | --- |
| Required Python suite | 23 tests passed. Includes extraction from the original bytes, reference rows, mapping, flags, two successive decisions, bad sheets and a partially unreadable document. |
| Independent reading | 2,223 ordered records on 33 pages matched checks of ID, street text, ZIP and both raw material labels. Python and PDF.js also agreed on all raw columns from this edition. |
| Notebook | 14 code cells ran locally in-process with the installed libraries. It unpacked three original PDF pages and actually parsed them. The example had 180 rows, 106 with an unknown side, 1 reviewed, 179 awaiting review. |
| Browser parser | Vendored PDF.js ran in Node against the original PDF and matched all 33 page checks. The interactive Chromium smoke test could not run in this sandbox. Hosted preview and fresh Colab runtime remain unverified. |

## Extraction and reference check

```sh
.venv/bin/python -m pytest -q -p no:cacheprovider
.venv/bin/python tools/check_source.py
.venv/bin/python -m afterpipe --input data/oberlin-2024-inventory.pdf --output-dir out
```

With the example decision applied to the full PDF, the CLI exported 2,223 records, 1 reviewed, 2,222 awaiting review, 623 flag entries and 572 records with an unknown side. [Full-PDF run manifest](test-output/full-pdf-manifest.json) Poppler is an optional system tool for rerunning the independent reading. The tests use the saved checks and need no Poppler executable. The reference method looks for a city, ZIP and county on one line. The two application readers look for a service-line ID and assign text to measured column boundaries. Page 18 has 69 records, while page 1 and page 33 each have 42. The earliest five field comparisons remain in the data folder. The full check compares PDF text paths and cannot establish physical material, completeness of the city’s records or accuracy on another PDF. [Source method](../data/SOURCES.md)

## Review and export

```sh
.venv/bin/python -m afterpipe --input data/sample-rows.json --review-file docs/example-review.csv --output-dir docs/test-output
```

The saved example file explicitly labels its note. The output includes 180 inventory records and 110 exception entries. A row can have two flags. Checking both printed labels removes the row from the queue while preserving both flags in the exceptions file. The manifest’s input SHA-256 is for the JSON in this command. [Actual CLI output](cli-output.txt) · [Manifest](test-output/run_manifest.json) · [Inventory](test-output/normalized_inventory.csv) · [Exceptions](test-output/exceptions.csv) · [Remaining queue](test-output/review_queue.csv)

## Notebook

```sh
.venv/bin/python tools/build_notebook.py
.venv/bin/python tools/run_notebook_inprocess.py notebooks/afterpipe.ipynb --skip-pip
.venv/bin/python tools/render_notebook_html.py notebooks/afterpipe.ipynb docs/notebook.html
```

The runner executes the Python and translates the install/writefile magics locally. Its temporary working directory starts empty. The notebook creates its package directories before the writefile cells, so the source files can also be written by IPython. `--skip-pip` uses installed dependencies. A second local run used IPython itself for all 13 non-install cells, including its real writefile magics. The imported package came from the newly unpacked source. The resulting manifest again showed 180 records, 1 reviewed, 179 awaiting review and 106 with an unknown side. The notebook includes its own example sheet and image and needs no data download. [Cell execution log](notebook-verify-output.txt) · [Executed notebook](notebook.html)
