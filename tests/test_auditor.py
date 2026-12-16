"""Unit tests for mdc_audit.auditor and sample dataset generation."""

import csv
import json
from pathlib import Path

import pandas as pd

from mdc_audit.auditor import (
    audit_audio_directory,
    audit_metadata,
    generate_csv_report,
    generate_json_report,
    generate_markdown_report,
    load_metadata_tsv,
)
from mdc_audit.sample_data import create_sample_dataset

def test_create_and_audit_sample_dataset(tmp_path: Path) -> None:
    tsv_path, clips_dir = create_sample_dataset(tmp_path, num_clips=12)
    assert tsv_path.is_file()
    assert clips_dir.is_dir()

    df = load_metadata_tsv(tsv_path)
    meta = audit_metadata(df)
    assert meta.total_clips == 12
    assert meta.unique_speakers == 8
    assert meta.avg_sentence_words is not None and meta.avg_sentence_words > 0

    audio = audit_audio_directory(clips_dir, max_files=20, metadata=df)
    assert audio.files_scanned == 12
    assert audio.clipped_files >= 2
    assert audio.high_silence_files >= 1

    report = generate_markdown_report("Test MDC", meta=meta, audio=audio, license_name="CC0-1.0")
    assert "# MDC Dataset Audit Report: Test MDC" in report
    assert "CC0-1.0" in report

def test_gender_imbalance_warning() -> None:
    df = pd.DataFrame(
        {
            "client_id": [f"u{i}" for i in range(10)],
            "sentence": ["hello world"] * 10,
            "gender": ["male_masculine"] * 9 + ["female_feminine"],
            "age": ["twenties"] * 10,
            "accents": ["Indian English"] * 10,
        }
    )
    meta = audit_metadata(df)
    assert any("Gender imbalance" in w for w in meta.warnings)


def test_speaking_rate_is_joined_from_metadata(tmp_path: Path) -> None:
    tsv_path, clips_dir = create_sample_dataset(tmp_path, num_clips=4)
    df = load_metadata_tsv(tsv_path)
    audio = audit_audio_directory(clips_dir, metadata=df)

    assert audio.files_scanned == 4
    assert all(metric.sentence_word_count is not None for metric in audio.file_metrics)
    assert all(metric.speaking_rate_wps is not None for metric in audio.file_metrics)
    assert all(metric.speaking_rate_wps > 0 for metric in audio.file_metrics)


def test_speaking_rate_flags_slow_and_fast_clips(tmp_path: Path) -> None:
    import numpy as np
    import soundfile as sf

    slow_file = tmp_path / "slow.wav"
    fast_file = tmp_path / "fast.wav"
    sample_rate = 1000
    waveform = np.zeros(sample_rate * 2, dtype=np.float32)
    sf.write(slow_file, waveform, sample_rate)
    sf.write(fast_file, waveform, sample_rate)

    from mdc_audit.auditor import audit_audio_file

    slow = audit_audio_file(slow_file, sentence="one", slow_speaking_rate_wps=1.0)
    fast = audit_audio_file(
        fast_file,
        sentence="one two three four five six seven eight nine",
        fast_speaking_rate_wps=4.0,
    )
    assert slow.speaking_rate_wps == 0.5
    assert slow.speaking_rate_flag == "slow"
    assert fast.speaking_rate_flag == "fast"


def test_speaking_rate_is_unavailable_without_matching_sentence(tmp_path: Path) -> None:
    _, clips_dir = create_sample_dataset(tmp_path, num_clips=1)
    audio = audit_audio_directory(clips_dir)
    assert audio.file_metrics[0].speaking_rate_wps is None
    assert audio.file_metrics[0].speaking_rate_flag is None


def test_json_report_contains_metadata_audio_and_warnings(tmp_path: Path) -> None:
    _, clips_dir = create_sample_dataset(tmp_path, num_clips=4)
    meta = audit_metadata(
        pd.DataFrame({"gender": ["male", "female"], "sentence": ["hello", "world"]})
    )
    audio = audit_audio_directory(clips_dir)
    report = json.loads(
        generate_json_report("JSON dataset", meta, audio, "CC0-1.0")
    )

    assert report["dataset_name"] == "JSON dataset"
    assert report["license"] == "CC0-1.0"
    assert report["metadata"]["total_clips"] == 2
    assert report["audio"]["files_scanned"] == 4
    assert isinstance(report["warnings"], list)


def test_csv_report_is_parseable_and_includes_audio_file_metrics(tmp_path: Path) -> None:
    _, clips_dir = create_sample_dataset(tmp_path, num_clips=3)
    audio = audit_audio_directory(clips_dir)
    report = generate_csv_report("CSV dataset", audio=audio, license_name="CC-BY-4.0")
    rows = list(csv.DictReader(report.splitlines()))

    assert rows[0] == {
        "section": "dataset",
        "metric": "name",
        "value": "CSV dataset",
    }
    assert any(row["section"] == "audio" and row["metric"] == "files_scanned" for row in rows)
    assert any(row["section"].startswith("audio_file_") for row in rows)
