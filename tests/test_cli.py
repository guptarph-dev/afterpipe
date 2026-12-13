import json

import pytest

from afterpipe.cli import main
from test_load import DATA


def test_help_documents_offline_inputs_and_review(capsys):
    with pytest.raises(SystemExit) as stopped:
        main(["--help"])
    assert stopped.value.code == 0
    help_text = capsys.readouterr().out
    assert "--input" in help_text
    assert "--review-file" in help_text
    assert "No server" in help_text


def test_cli_runs_real_sample_end_to_end(tmp_path, capsys):
    exit_code = main(["--input", str(DATA / "sample-rows.json"), "--output-dir", str(tmp_path)])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Rows processed: 180" in captured.out
    assert "Unknown-material flags: 106" in captured.out
    manifest = json.loads((tmp_path / "run_manifest.json").read_text(encoding="utf-8"))
    assert manifest["row_count"] == 180
    assert (tmp_path / "normalized_inventory.csv").is_file()
