# Browser entry checks · December 13, 2026

Run from `project_astra/` on the supplied Node 20 environment:

```sh
node --harmony-iterator-helpers --experimental-default-type=module app/docs/verify_core.mjs
```

This command runs the same document-opening and page-reading functions as the browser interface. It reads the bundled PDF with the vendored PDF.js worker. It verifies 2,223 entries and compares the order, IDs, street text, ZIPs and the two raw material labels against the 33 independent Poppler page checks. It compares the serialized sample and full dataset, exercises both uncertainty qualifiers, rejects unsupported review edits and confirms the export counts. [Recorded result](test-output/core-results.json)

To regenerate the serialized row files after a parser change, append `--refresh-data` to the command. Independent page checks must pass first.

The first 180 records contain 106 with an unknown side. After one automated example decision the review queue has 179 rows, the inventory has 180 and the exceptions sheet has 110 flag entries.

The optional interactive check is `python app/docs/verify_app.py` with Playwright and Chromium installed. It opens a real row, checks the required note, downloads the files from a filtered view and loads the full local document. Chromium startup was blocked by the sandbox’s socket restrictions during this revision. The local Node check covers the parser and review logic. The interactive controls, source-strip rendering and public preview still need a browser run. The original December 12 browser run predates the changes here.
