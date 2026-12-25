"""Tests for quarantine list collection, CSV export, and CLI flag handling."""

import csv
import io
import re
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
from typer.testing import CliRunner

from mdc_audit import cli
from mdc_audit.auditor import (
    AudioAuditResult,
    AudioFileMetrics,
    audit_audio_directory,
    collect_quarantine_clips,
    generate_quarantine_csv,
)

runner = CliRunner()


def test_collect_quarantine_clips_handles_none_and_invalid_threshold():
    assert collect_quarantine_clips(None) == []
    with pytest.raises(ValueError, match="silence_warn_ratio"):
        collect_quarantine_clips(
            AudioAuditResult(
                files_scanned=0,
                total_duration_sec=0.0,
                avg_duration_sec=0.0,
                sample_rates={},
                clipped_files=0,
                high_silence_files=0,
            ),
            silence_warn_ratio=1.5,
        )


def test_collect_quarantine_clips_and_csv_reasons():
    audio = AudioAuditResult(
        files_scanned=3,
        total_duration_sec=3.0,
        avg_duration_sec=1.0,
        sample_rates={16000: 3},
        clipped_files=1,
        high_silence_files=1,
        noisy_files=1,
        file_metrics=[
            AudioFileMetrics(
                filename="clean.wav",
                duration_sec=1.0,
                sample_rate=16000,
                channels=1,
                rms_db=-18.0,
                peak_amplitude=0.5,
                is_clipped=False,
                silence_ratio=0.1,
                dc_offset=0.0,
                zero_crossing_rate=0.05,
                snr_db=35.0,
                snr_flag="clean",
            ),
            AudioFileMetrics(
                filename="bad.wav",
                duration_sec=1.0,
                sample_rate=16000,
                channels=1,
                rms_db=-3.0,
                peak_amplitude=1.0,
                is_clipped=True,
                silence_ratio=0.75,
                dc_offset=0.0,
                zero_crossing_rate=0.1,
                snr_db=10.0,
                snr_flag="noisy",
            ),
        ],
        warnings=["Failed to read broken.wav: Format not recognised."],
        unreadable_files=["broken.wav"],
    )

    entries = collect_quarantine_clips(audio)
    assert entries == [
        {"filename": "bad.wav", "reasons": ["clipped", "high_silence", "low_snr"]},
        {"filename": "broken.wav", "reasons": ["unreadable"]},
    ]

    csv_text = generate_quarantine_csv(audio)
    rows = list(csv.reader(io.StringIO(csv_text)))
    assert rows == [
        ["filename", "reasons"],
        ["bad.wav", "clipped;high_silence;low_snr"],
        ["broken.wav", "unreadable"],
    ]


def test_audit_audio_directory_and_cli_quarantine_out(tmp_path):
    clips = tmp_path / "clips"
    clips.mkdir()
    sr = 16000

    t = np.linspace(0, 1.0, sr, endpoint=False)
    clean = 0.25 * np.sin(2 * np.pi * 440 * t)
    clean[: int(0.2 * sr)] = 0.001 * np.sin(2 * np.pi * 440 * t[: int(0.2 * sr)])
    sf.write(clips / "clean.wav", clean, sr)

    rng = np.random.default_rng(42)
    noisy = 0.05 * rng.normal(size=sr)
    sf.write(clips / "noisy.wav", noisy, sr)

    clipped = np.clip(1.5 * np.sin(2 * np.pi * 440 * t), -1.0, 1.0)
    sf.write(clips / "clipped.wav", clipped, sr)

    silent = np.zeros(sr, dtype=np.float32)
    silent[:800] = 0.1 * np.sin(2 * np.pi * 440 * t[:800])
    sf.write(clips / "silent.wav", silent, sr)

    (clips / "corrupt.wav").write_bytes(b"not a valid wave file")

    result = audit_audio_directory(clips)
    assert "corrupt.wav" in result.unreadable_files
    by_name = {item["filename"]: item["reasons"] for item in collect_quarantine_clips(result)}
    assert "clean.wav" not in by_name
    assert "low_snr" in by_name["noisy.wav"]
    assert "clipped" in by_name["clipped.wav"]
    assert "high_silence" in by_name["silent.wav"]
    assert by_name["corrupt.wav"] == ["unreadable"]

    quarantine_path = tmp_path / "out" / "quarantine.csv"
    cli_res = runner.invoke(
        cli.app,
        ["run", "--audio-dir", str(clips), "--quarantine-out", str(quarantine_path), "--quiet"],
    )
    assert cli_res.exit_code == 0, cli_res.output
    assert cli_res.stdout == ""
    written = list(csv.reader(quarantine_path.open(encoding="utf-8")))
    assert written[0] == ["filename", "reasons"]
    written_map = {row[0]: row[1].split(";") for row in written[1:]}
    assert "clean.wav" not in written_map
    assert "clipped" in written_map["clipped.wav"]
    assert "high_silence" in written_map["silent.wav"]
    assert written_map["corrupt.wav"] == ["unreadable"]


def test_cli_quarantine_out_requires_audio_dir(tmp_path):
    metadata = tmp_path / "validated.tsv"
    metadata.write_text("path\tsentence\na.wav\thello\n", encoding="utf-8")
    res = runner.invoke(
        cli.app,
        [
            "run",
            "--metadata",
            str(metadata),
            "--quarantine-out",
            str(tmp_path / "quarantine.csv"),
        ],
        env={"NO_COLOR": "1", "TERM": "dumb"},
    )
    assert res.exit_code != 0
    clean_output = re.sub(r"\x1b\[[0-9;]*m", "", res.output)
    assert "--audio-dir" in clean_output


def test_app_exposes_quarantine_csv_download():
    app_src = (Path(__file__).resolve().parent.parent / "app.py").read_text(encoding="utf-8")
    assert "generate_quarantine_csv" in app_src
    assert "Download Quarantine CSV" in app_src
