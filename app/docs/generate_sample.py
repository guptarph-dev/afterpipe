"""Regenerate the browser fixtures after checking the PDF against page references."""

import subprocess
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
subprocess.run(["node", "--harmony-iterator-helpers", "--experimental-default-type=module",
                "app/docs/verify_core.mjs", "--refresh-data"], cwd=PROJECT, check=True)
