"""Make a readable, offline HTML copy from already-executed notebook cells."""

import argparse
import html
import json
import re
from pathlib import Path


def markdown(cell):
    content = "".join(cell["source"])
    parts = []
    for paragraph in content.strip().split("\n\n"):
        if paragraph.startswith("!["):
            name = re.search(r"attachment:([^)]+)", paragraph)[1]
            data = cell["attachments"][name]["image/png"]
            parts.append(f'<img src="data:image/png;base64,{data}" alt="First data rows on page 1">')
            continue
        for line in paragraph.splitlines():
            text = html.escape(line)
            text = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', text)
            text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
            tag = "h1" if text.startswith("# ") else "h2" if text.startswith("## ") else "p"
            parts.append(f"<{tag}>{text.removeprefix('## ').removeprefix('# ')}</{tag}>")
    return "".join(parts)


def render(notebook_path, output_path):
    notebook = json.loads(notebook_path.read_text())
    body = []
    for cell in notebook["cells"]:
        if cell["cell_type"] == "markdown":
            body.append(markdown(cell))
            continue
        source = "".join(cell["source"])
        if "#@title Unpack" in source:
            source = source.splitlines()[0]
        title = source.splitlines()[0] if source.startswith(("%%writefile", "#@title")) else "Python"
        body.append(f"<details><summary>Cell {cell['execution_count']} · {html.escape(title)}</summary><pre>{html.escape(source)}</pre></details>")
        for output in cell["outputs"]:
            if output["output_type"] == "stream":
                body.append("<pre>" + html.escape("".join(output["text"])) + "</pre>")
            elif "text/html" in output.get("data", {}):
                body.append("<div class='table'>" + "".join(output["data"]["text/html"]) + "</div>")
            else:
                body.append("<pre>" + html.escape("".join(output.get("data", {}).get("text/plain", ""))) + "</pre>")
    style = """body{max-width:900px;margin:3em auto;padding:0 1.2em;color:#163a3d;background:#faf9f3;font:17px/1.5 system-ui}
h1,h2{line-height:1.1;font-family:Georgia,serif}h2{margin-top:1.6em}summary{cursor:pointer}details{font-size:14px;margin:.3em 0}
pre,.table{overflow:auto;background:#edf1eb;padding:1em}pre{white-space:pre-wrap;overflow-wrap:anywhere}table{border-collapse:collapse;font-size:14px}td,th{padding:5px;text-align:left}img{max-width:100%;height:auto}a{color:#215e58}"""
    output_path.write_text("<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>AfterPipe · Executed notebook</title><style>" + style + "</style><main>" + "\n".join(body) + "</main></html>", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("notebook", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.notebook, args.output)
