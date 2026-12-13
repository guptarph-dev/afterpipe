# Where the rows came from

The source is the City of Oberlin Water Department’s **2024 Lead Service Line Inventory**, PWS ID OH4700911. The project retrieved the 33-page PDF on December 12, 2026 and checked the publisher’s page again on December 13. The original file is bundled as `oberlin-2024-inventory.pdf`. SHA-256 is `35c859627a7b590d2641688641be4ce53593076e92949ff118883f854c26c8cf`. The city posts the document publicly. Its reuse license is unknown. The code’s MIT license applies only to AfterPipe code. [City inventory](https://cityofoberlin.com/wp-content/uploads/2025/03/2024-Lead-Service-Line-Inventory.pdf) · [Publisher’s index and inspection plan](https://cityofoberlin.com/city-government/departments/public-works/water-department/)

## Reading this edition

Page 1 has three template examples. Data-row numbering starts immediately below them, then restarts at 1 on each page. Several ID characters are white on white in the page rendering and are available in the PDF text layer. Use the street, both material columns and page position to find a row visually. The separate “Was Material Ever Previously Lead?” column records history. An “Unknown” in that column alone does not count as an unknown side.

The first three pages have 42, 69 and 69 data rows. In the 180-row sample, 106 rows have an unknown material label on at least one side. The entire file contains 2,223 data rows, including 14 letter-bearing IDs on page 18. The 572 full-file rows with an unknown side are a count of entries in this edition. A later inspection can change what is known about a line. [Page 1](https://cityofoberlin.com/wp-content/uploads/2025/03/2024-Lead-Service-Line-Inventory.pdf#page=1) · [Page 18](https://cityofoberlin.com/wp-content/uploads/2025/03/2024-Lead-Service-Line-Inventory.pdf#page=18)

## Files and checks

- `sample-rows.json` and `full-extracted-rows.json` are outputs from the browser’s PDF.js reader. Python independently reads the same original using pdfplumber. The older 2,209-row extraction omitted records.
- `ground-truth-first5.json` preserves five original page-1 spot checks. `page-checks.json` has ordered per-page checks of ID, joined street number and name, ZIP and both material labels. The independent reading uses Poppler text and finds records by the city, ZIP and county cells. Regenerate the comparison with `python tools/check_source.py`. Agreement between readers cannot establish what is underground.
- The notebook embeds the first three pages copied from the original, and an image cropped from page 1. Its manifest hashes the excerpt it actually opened. The CLI hashes the input file it receives, which may also be JSON or CSV.

## Context

Retrieved December 13, 2026. Michigan’s August announcement specifically concerns Flint’s known active lead service lines. EPA describes inventories and locations as a first step in replacement work. Oberlin describes physical inspections to resolve unknown material on either side of the curb valve. [Michigan announcement](https://www.michigan.gov/whitmer/news/press-releases/2026/08/13/icymi-whitmer-mayor-sheldon-mark-milestone-completed-lead-service-line-replacement-in-flint) · [EPA inventory guidance](https://www.epa.gov/ground-water-and-drinking-water/planning-and-developing-service-line-inventory) · [Oberlin inspection plan](https://cityofoberlin.com/city-government/departments/public-works/water-department/)
