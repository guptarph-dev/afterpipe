# AI use

I used AI tools to build AfterPipe, and I want to be specific about where.

- **Idea and sources:** AI-assisted research suggested the problem and the first source leads. I read the sources it pointed to, and every claim in this repo is tied to a page I can open (see [data/SOURCES.md](data/SOURCES.md) and [docs/SEARCH_LEDGER.md](docs/SEARCH_LEDGER.md)).
- **Code:** an open model (Kimi) wrote the first version of the Python package, the browser app, the notebook and the tests. OpenAI's Codex (GPT) then revised the parsers, the review workflow, the source checks and the notebook. Anthropic's Claude reviewed an earlier draft against the judging rubric.
- **Writing:** the README, the video script and the form answers were drafted with AI help and edited for this entry.
- **Video:** the narration is my own voice, reading that script. The slides are screenshots of the real PDF and real runs of the code. The captions are the script text. No AI voice or AI-generated pictures are in the video.
- **Test data:** the review note in the notebook is a labeled example, not a real inspection.

The code uses pdfplumber and pandas. The browser version uses Mozilla PDF.js under its Apache-2.0 license. Oberlin's PDF has its own [source and reuse notes](data/SOURCES.md).
