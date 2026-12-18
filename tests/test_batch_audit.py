"""Tests for batch multi-language auditing."""

import csv
from pathlib import Path

from typer.testing import CliRunner

from mdc_audit.auditor import (
    generate_batch_csv_report,
    generate_batch_markdown_report,
    run_batch_audit,
)
from mdc_audit.cli import app
from mdc_audit.sample_data import create_sample_dataset


def test_batch_audit_scans_language_folders_in_sorted_order(tmp_path: Path) -> None:
    create_sample_dataset(tmp_path / "hi", num_clips=3)
    create_sample_dataset(tmp_path / "en", num_clips=4)

    result = run_batch_audit(tmp_path)

    assert [item.language for item in result.languages] == ["en", "hi"]
    assert [item.metadata.total_clips for item in result.languages] == [4, 3]
    assert [item.audio.files_scanned for item in result.languages] == [4, 3]
    assert result.warnings == []


def test_batch_audit_warns_and_continues_past_invalid_folder(tmp_path: Path) -> None:
    create_sample_dataset(tmp_path / "en", num_clips=2)
    (tmp_path / "notes").mkdir()

    result = run_batch_audit(tmp_path)

    assert [item.language for item in result.languages] == ["en"]
    assert result.warnings == [
        "Skipped 'notes': expected validated.tsv and clips/."
    ]


def test_batch_audit_empty_parent_reports_no_datasets(tmp_path: Path) -> None:
    result = run_batch_audit(tmp_path)

    assert result.languages == []
    assert result.warnings == [
        "No language datasets found in the parent directory."
    ]


def test_batch_audit_missing_parent_raises(tmp_path: Path) -> None:
    missing = tmp_path / "missing"

    try:
        run_batch_audit(missing)
    except ValueError as exc:
        assert "does not exist" in str(exc)
    else:
        raise AssertionError("run_batch_audit should reject a missing parent")


def test_batch_reports_share_the_same_rows(tmp_path: Path) -> None:
    create_sample_dataset(tmp_path / "en", num_clips=4)
    create_sample_dataset(tmp_path / "hi", num_clips=3)
    (tmp_path / "notes").mkdir()
    result = run_batch_audit(tmp_path)

    markdown = generate_batch_markdown_report(result)
    rows = list(csv.DictReader(generate_batch_csv_report(result).splitlines()))

    assert "| en | 4 |" in markdown
    assert "| hi | 3 |" in markdown
    assert "Skipped 'notes'" in markdown
    assert [row["language"] for row in rows] == ["en", "hi"]
    assert [row["total_clips"] for row in rows] == ["4", "3"]
    assert [row["files_scanned"] for row in rows] == ["4", "3"]


def test_batch_cli_prints_markdown_and_csv(tmp_path: Path) -> None:
    create_sample_dataset(tmp_path / "en", num_clips=2)
    runner = CliRunner()

    markdown = runner.invoke(app, ["batch", str(tmp_path)])
    csv_result = runner.invoke(app, ["batch", str(tmp_path), "--format", "csv"])

    assert markdown.exit_code == 0
    assert "| en | 2 |" in markdown.output
    assert csv_result.exit_code == 0
    assert "language,total_clips" in csv_result.output


def test_batch_cli_rejects_missing_parent_and_bad_format(tmp_path: Path) -> None:
    runner = CliRunner()

    missing = runner.invoke(app, ["batch", str(tmp_path / "missing")])
    bad_format = runner.invoke(app, ["batch", str(tmp_path), "--format", "json"])

    assert missing.exit_code == 1
    assert "does not exist" in missing.output
    assert bad_format.exit_code != 0
