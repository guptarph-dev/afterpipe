# What already exists

My starting question was whether a reader who found Oberlin’s public PDF could take one street to a meeting and let someone check each label back on the page. The city already documents its own inspection work with Arcadis. I’m using the public inventory as a dated source. I have no evidence of a workflow problem inside the water department. [Oberlin Water Department](https://cityofoberlin.com/city-government/departments/public-works/water-department/)

On December 12 the project search used `lead service line inventory PDF to CSV`, `LCRR data validator PDF` and `lead service line open data address level`. On December 13, 2026, the comparison below was checked against the publishers’ pages, including the closest general-purpose PDF tool. These are documented capabilities. The local Poppler comparison was run on this exact PDF.

| Starting point | What someone can already do | Work left for this particular question |
| --- | --- | --- |
| A table in a PDF | Draw a box around a table, inspect a preview and export it. Tabula supports text PDFs. [Tabula instructions](https://tabula.technology/) | Decide which rows are template examples, track the two ownership columns, and carry citations and review decisions into the result. |
| A CSV or Excel inventory | Upload a spreadsheet, map columns and address validation issues. [BlueConduit’s Getting Started guide](https://blueconduit.com/post/blueconduit-launches-free-data-validation-tool-for-lcrr-compliance/) | First obtain the spreadsheet from the PDF the city posted. I checked the guide and did not run its hosted validator. |
| A water-system name | Download counts with one row per system. [Lead Pipe Map data dictionary](https://leadpipemap.com/data/) | Find the two printed labels for a particular street record. |
| A utility building its inventory | Start with EPA’s Excel template and inventory guidance. [EPA inventory resources](https://www.epa.gov/ground-water-and-drinking-water/planning-and-developing-service-line-inventory) | A blank template helps collect records. It does not populate itself from this dated city document. |

## A comparison anyone can repeat

From the Python repository, run `pdftotext -layout data/oberlin-2024-inventory.pdf -` with Poppler installed. Page 1 includes three template examples before the first North Cedar Street row. Page 18 includes IDs with a letter in the middle. Plain text preserves those characters. In the old AfterPipe export, fourteen legitimate entries disappeared because the ID rule expected only digits. [Source, page 18](https://cityofoberlin.com/wp-content/uploads/2025/03/2024-Lead-Service-Line-Inventory.pdf#page=18) · [Poppler](https://poppler.freedesktop.org/)

This is the part I could add in a day. The reader gets the right rows, a way to check both sides on the city’s page, and a note that travels with the exported record. Someone could assemble that process from other tools. I didn’t find this particular checked, local Oberlin workflow in the sources above. I haven’t tested whether a resident would choose it over opening the PDF.
