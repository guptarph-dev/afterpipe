# AfterPipe

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/guptarph-dev/afterpipe/blob/main/notebooks/afterpipe.ipynb)

The first real row in Oberlin, Ohio’s 2024 pipe inventory has two answers. The city’s side of the line says **“Unknown - Likely Lead.”** The customer’s side says **“Galvanized.”** I wanted to be able to take that row to a water meeting, ask what had been checked since 2024, and show somebody exactly where my question came from. [Original PDF, page 1](data/oberlin-2024-inventory.pdf#page=1)

## After the headlines

In 2016 the EPA issued an emergency order over Flint’s drinking water. In August 2026 Michigan announced that Flint had replaced its last known active lead service line. That word *known* sent me to a different city’s records. Oberlin describes crews exposing pipe on both sides of a curb valve because a paper record can leave either side uncertain. North Cedar is on its list of streets for inspection. [EPA on Flint](https://www.epa.gov/newsreleases/epa-lifts-2016-emergency-order-drinking-water-flint-michigan) · [Michigan’s announcement](https://www.michigan.gov/whitmer/news/press-releases/2026/08/13/icymi-whitmer-mayor-sheldon-mark-milestone-completed-lead-service-line-replacement-in-flint) · [Oberlin’s inspection plan](https://cityofoberlin.com/city-government/departments/public-works/water-department/)

A resident or reporter can use AfterPipe to see which entries on one street still carried an unknown label in this edition. In the first three pages, 106 of 180 entries have an unknown side. If someone copies one of them into a spreadsheet, the exact words, the page and their review note should make the trip too. EPA identifies locating lines as a first step in replacement work. [EPA inventory guidance](https://www.epa.gov/ground-water-and-drinking-water/planning-and-developing-service-line-inventory) · [How I counted](data/SOURCES.md)

## Try one row

Open the [executed notebook](notebooks/afterpipe.ipynb) or its [readable HTML copy](docs/notebook.html). To run it yourself, click the Open in Colab badge above and choose **Runtime, then Run all**. It carries three original pages inside it and parses them live. Installation needs internet in a fresh runtime. The saved outputs were run locally.

The entry’s browser reader has the same example under **Explore the first 3 pages**. Select a street to open its printed row and save a note. **Read all 33 pages** parses the full PDF locally.

1. Read the first North Cedar row against the page image. There are two material columns and a separate question about prior lead.
2. Follow the notebook’s labeled example review. It records the printed words, the page and a note.
3. Open the four exports. The example leaves **180 inventory records, 1 checked transcription, 179 awaiting review and 106 with an unknown side**. Checking the transcription answers a question about the document. It takes separate evidence to identify a physical pipe.

![Crop from the first three real rows of the city inventory](docs/source-first-rows.png)

## Run the full PDF locally

From this repository, with Python 3.10 or newer:

```sh
python -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
.venv/bin/python -m afterpipe --input data/oberlin-2024-inventory.pdf --output-dir out
.venv/bin/python -m pytest -q -p no:cacheprovider
```

On Windows, use `.venv\Scripts\python.exe` for the virtual-environment interpreter. To use the quick sample, change the input to `data/sample-rows.json`. After setup, the command runs offline.

| Output | What I’d use it for |
| --- | --- |
| `normalized_inventory.csv` | Filter a street. Read the two original labels beside their mappings. Follow `source_page_url` back to the page. |
| `review_queue.csv` | Pick a row, check the PDF, and record what the page supports. |
| `exceptions.csv` | Find a flagged condition, including an unknown side or galvanized history needing review. A checked row can still have flags. |
| `run_manifest.json` | Check counts and the SHA-256 of the input used for this run. |

Save a copy of the queue as `decisions.csv`. Keep the rows you want to review and their identifying columns. Add your observation in `review_note` and set `review_status` to `reviewed`. Then rerun:

```sh
.venv/bin/python -m afterpipe --input data/oberlin-2024-inventory.pdf --review-file decisions.csv --output-dir out-reviewed
```

For a reproducible sample run, use `--input data/sample-rows.json --review-file docs/example-review.csv`. That sheet contains one labeled example decision.

For another pass, add a second `--review-file` after the first. A stale exported sheet, an ambiguous row or a repeated decision in the same sheet raises an error. For a recognized label, review can keep the printed mapping or mark it unknown. A blank side cannot become a known material. A reviewer can map unfamiliar wording with an explanatory note. Older sheets carrying only page and row need a unique match and should only be used with the exact same edition.

## What surprised me in the build

The first parser passed its tests and still skipped fourteen records. Page 18 has IDs like `24*1514A*2`. I’d been treating the middle as a number. I now count the records a second way, from the location cells, and compare both readers against that separate text extraction. The result is 2,223 rows across 33 pages. My check covers the ordered IDs, street text, ZIPs and both material labels on every page. It measures agreement with the file. Nobody inspected 2,223 pipes for this project. [Page 18 of the source](https://cityofoberlin.com/wp-content/uploads/2025/03/2024-Lead-Service-Line-Inventory.pdf#page=18) · [Reproduce the checks](docs/VERIFY.md)

## Why I built this part

Tabula can already pull tables out of text PDFs. BlueConduit documents a validator that starts with CSV or Excel. Lead Pipe Map offers a download with one row per water system. I could use any of those for a different part of this job. The piece I couldn’t find in the tools I checked was a ready way to take this particular public PDF through a source check and hand the next reader the exact row with my note. [Tabula](https://tabula.technology/) · [BlueConduit](https://blueconduit.com/post/blueconduit-launches-free-data-validation-tool-for-lcrr-compliance/) · [Lead Pipe Map](https://leadpipemap.com/data/) · [Search notes and comparison](docs/SEARCH_LEDGER.md)

I kept one layout because in a day I could test it right down to the last record. A scan or a different city’s layout needs new work. I haven’t measured time saved or tested adoption. My next test would be to hand someone a flagged row from another page and ask them to trace it back without my help. I’d record where they get stuck before adding another city.

[Source and license notes](data/SOURCES.md) · [AI disclosure](AI_DISCLOSURE.md) · [Code license](LICENSE)
