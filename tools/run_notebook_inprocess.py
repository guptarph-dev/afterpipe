"""Execute notebook code in one namespace without Jupyter, IPython, or ports."""

import argparse
import ast
import contextlib
import html
import io
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import traceback


def run_code(source, namespace):
    tree = ast.parse(source, mode="exec")
    result = None
    if tree.body and isinstance(tree.body[-1], ast.Expr):
        final = tree.body.pop()
        exec(compile(tree, "<notebook>", "exec"), namespace)
        result = eval(compile(ast.Expression(final.value), "<notebook>", "eval"), namespace)
    else:
        exec(compile(tree, "<notebook>", "exec"), namespace)
    return result


def output_for_result(result):
    if result is None:
        return None
    data = {"text/plain": repr(result)}
    if hasattr(result, "_repr_html_"):
        data["text/html"] = result._repr_html_()
    return {"output_type": "execute_result", "metadata": {}, "data": data, "execution_count": None}


def execute_notebook(path, skip_pip=False):
    notebook_path = Path(path).resolve()
    notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
    namespace = {"__name__": "__notebook__"}
    executed = 0
    with tempfile.TemporaryDirectory(prefix="afterpipe-notebook-") as temporary:
        previous = Path.cwd()
        os.chdir(temporary)
        try:
            for cell in notebook["cells"]:
                if cell.get("cell_type") != "code":
                    continue
                source = "".join(cell.get("source", []))
                outputs = []
                stream = io.StringIO()
                try:
                    with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
                        if source.startswith("%%writefile "):
                            first, content = source.split("\n", 1)
                            target = Path(first[len("%%writefile "):].strip())
                            target.parent.mkdir(parents=True, exist_ok=True)
                            target.write_text(content, encoding="utf-8")
                            print(f"Wrote {target}")
                        elif source.startswith("%pip "):
                            arguments = shlex.split(source[len("%pip "):])
                            if skip_pip:
                                print("[verification] pip cell translated; using the prepared virtual environment")
                            else:
                                completed = subprocess.run([sys.executable, "-m", "pip", *arguments], text=True, capture_output=True)
                                print(completed.stdout, end="")
                                print(completed.stderr, end="", file=sys.stderr)
                                if completed.returncode:
                                    raise RuntimeError(f"pip exited {completed.returncode}")
                        elif source.startswith("%") or source.startswith("!"):
                            raise RuntimeError("Unsupported notebook magic or shell command")
                        else:
                            result = run_code(source, namespace)
                            result_output = output_for_result(result)
                            if result_output:
                                outputs.append(result_output)
                except Exception as error:
                    outputs.append({"output_type": "error", "ename": type(error).__name__, "evalue": str(error), "traceback": traceback.format_exc().splitlines()})
                    cell["outputs"] = outputs
                    notebook_path.write_text(json.dumps(notebook, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
                    raise
                text = stream.getvalue()
                if text:
                    outputs.insert(0, {"output_type": "stream", "name": "stdout", "text": text})
                executed += 1
                cell["execution_count"] = executed
                for output in outputs:
                    if output.get("output_type") == "execute_result":
                        output["execution_count"] = executed
                cell["outputs"] = outputs
                notebook_path.write_text(json.dumps(notebook, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
                print(f"Cell {executed}: PASS ({len(outputs)} output(s))")
        finally:
            os.chdir(previous)
    print(f"Executed {executed} code cells in-process; outputs saved to {notebook_path}")
    return executed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("notebook", type=Path)
    parser.add_argument("--skip-pip", action="store_true", help="Translate but do not rerun pip; dependencies must already be installed")
    args = parser.parse_args()
    count = execute_notebook(args.notebook, args.skip_pip)
    print(f"PASS: {count} cells")


if __name__ == "__main__":
    main()
