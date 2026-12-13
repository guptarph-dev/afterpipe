"""Offline command-line entry point. No server, sockets, or listening ports."""

import argparse
from pathlib import Path
from typing import Sequence

from .export import export_bundle
from .extract import SOURCE_URL, extract_oberlin_pdf
from .load import load_records
from .review import apply_review_file, prepare_records


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="afterpipe",
        description="Convert Oberlin inventory rows or PDF into source-linked CSVs. No server; no automatic network access.",
        epilog="No server is started. Unknown labels remain unknown and require human review.",
    )
    parser.add_argument("--input", required=True, type=Path, help="Bundled/extracted .json, .csv, or the Oberlin text-based .pdf")
    parser.add_argument("--output-dir", type=Path, default=Path("out"), help="Directory for CSVs and run_manifest.json (default: out)")
    parser.add_argument("--review-file", type=Path, action="append", default=[], help="Completed review CSV. Repeat in order to carry earlier decisions forward.")
    parser.add_argument("--source-url", default=SOURCE_URL, help="Public source URL recorded during PDF extraction")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return run(args)
    except (OSError, ValueError) as error:
        parser.exit(2, f"afterpipe: {error}\n")


def run(args: argparse.Namespace) -> int:
    if args.input.suffix.lower() == ".pdf":
        source_rows = extract_oberlin_pdf(args.input, args.source_url)
    else:
        source_rows = load_records(args.input)
    rows = prepare_records(source_rows)
    for review_path in args.review_file:
        apply_review_file(rows, review_path)
    paths = export_bundle(rows, args.output_dir, source_path=args.input)
    unknown_count = sum("unknown_material_preserved" in row["flags"] for row in rows)
    print(f"Rows processed: {len(rows)}")
    print(f"Unknown-material flags: {unknown_count}")
    print(f"Reviewed rows: {sum(row['review_status'] == 'reviewed' for row in rows)}")
    for name, path in paths.items():
        print(f"{name}: {path}")
    return 0
