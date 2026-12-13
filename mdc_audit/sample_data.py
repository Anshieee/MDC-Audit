"""Generate a small synthetic MDC/Common Voice-style sample dataset for local demos and tests."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import soundfile as sf


def create_sample_dataset(output_dir: str | Path, num_clips: int = 24) -> tuple[Path, Path]:
    """Create a sample `validated.tsv` and synthetic `.wav` clips in `output_dir`."""
    root = Path(output_dir)
    clips_dir = root / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(42)
    sample_rate = 16000

    genders = ["male_masculine", "female_feminine", "male_masculine", "unspecified"]
    ages = ["twenties", "thirties", "fourties", "teens"]
    accents = ["Indian English", "United States English", "British English", "unspecified"]
    sentences = [
        "Open speech datasets empower local language technology.",
        "Please validate the audio quality before training.",
        "Mozilla Data Collective hosts community voice corpora.",
        "Clear pronunciation helps automatic speech recognition.",
    ]

    rows = []
    for i in range(num_clips):
        filename = f"sample_clip_{i:03d}.wav"
        duration = float(rng.uniform(1.5, 4.0))
        t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)

        # Mix a clean tone + light noise; intentionally clip 2 files and add silence to 2 files
        freq = float(rng.uniform(180, 320))
        signal = 0.25 * np.sin(2 * np.pi * freq * t) + 0.01 * rng.standard_normal(len(t))
        if i in (2, 11):
            signal *= 5.0  # intentional clipping
        if i in (5, 17):
            signal[: int(len(signal) * 0.65)] = 0.0  # intentional dead air

        signal = np.clip(signal, -1.0, 1.0).astype(np.float32)
        sf.write(clips_dir / filename, signal, sample_rate)

        rows.append(
            {
                "client_id": f"spk_{i % 8:02d}",
                "path": filename,
                "sentence": sentences[i % len(sentences)],
                "gender": genders[i % len(genders)],
                "age": ages[i % len(ages)],
                "accents": accents[i % len(accents)],
                "up_votes": int(rng.integers(2, 5)),
                "down_votes": int(rng.integers(0, 2)),
            }
        )

    tsv_path = root / "validated.tsv"
    pd.DataFrame(rows).to_csv(tsv_path, sep="\t", index=False)
    return tsv_path, clips_dir
