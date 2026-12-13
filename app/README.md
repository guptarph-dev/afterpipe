# AfterPipe in the browser

I start with the first North Cedar Street row. One side says “Unknown - Likely Lead” and the other says “Galvanized.” This reader lets me check the city’s page and write down exactly what the record supports. [Oberlin’s PDF](https://cityofoberlin.com/wp-content/uploads/2025/03/2024-Lead-Service-Line-Inventory.pdf#page=1)

1. Open the static app in a modern browser. Select **Explore the first 3 pages** for the 180-row sample or **Read all 33 pages** to parse the bundled PDF on the device. The file picker accepts a local copy of the supported text layout.
2. Find a street, open its row, and compare the displayed materials with the original strip. The full original page is a second way to check the transcription.
3. Enter a review note and save. An unknown side keeps its uncertainty. “Checked” describes the transcription. The inventory says nothing about a later inspection.
4. Export the inventory, exceptions, remaining review queue or manifest. Exports cover the whole loaded set even if the screen is filtered. Download before closing or replacing the inventory. To carry decisions into Python, pass the downloaded inventory CSV as `--review-file` with the corresponding source input.

The app consists of local static files, including PDF.js. For a local copy, serve this directory with `python -m http.server 8000 --bind 127.0.0.1` and open `http://127.0.0.1:8000`. Sample review and parsing use local assets. Source links can open the publisher’s website.

[Checks and limitations](docs/VERIFY.md) · [Search notes](docs/SEARCH_LEDGER.md) · [Source and reuse notes](data/SOURCES.md) · [AI use](AI_DISCLOSURE.md)
