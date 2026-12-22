"""Streamlit dashboard for MDC Dataset Quality & Bias Auditor."""

from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import soundfile as sf
import streamlit as st

from mdc_audit.auditor import (
    adapt_metadata,
    audit_audio_directory,
    audit_metadata,
    generate_csv_report,
    generate_html_report,
    generate_json_report,
    generate_markdown_report,
    load_metadata_tsv,
)
from mdc_audit.sample_data import create_sample_dataset

st.set_page_config(
    page_title="MDC Dataset Quality & Bias Auditor",
    page_icon="🎙️",
    layout="wide",
)

st.title("🎙️ MDC Dataset Quality & Bias Auditor")
st.caption(
    "Deterministic demographic balance & audio health auditing for **Mozilla Data Collective** speech datasets (`No AI`)."
)

with st.sidebar:
    st.header("Dataset Input")
    mode = st.radio(
        "Choose input source:",
        ["Load Built-in Sample Dataset", "Upload Metadata TSV/CSV", "Local Folder Path"],
    )
    dataset_name = st.text_input("Dataset Name", value="Mozilla Data Collective Sample")
    license_name = st.text_input("Dataset License", value="CC0-1.0 / Verify on MDC")
    max_audio_files = st.slider("Max audio clips to scan", 10, 500, 100, step=10)
    snr_threshold_db = st.slider("Noisy-clip SNR threshold (dB)", 0.0, 40.0, 20.0, step=1.0)

    st.divider()
    st.header("Warning Thresholds")
    gender_imbalance_percent = st.slider(
        "Gender imbalance threshold (%)", 50, 100, 70, step=1,
        help="Warn when one labeled gender exceeds this percentage of labeled clips.",
    )
    clipping_threshold = st.slider(
        "Audio clipping peak threshold", 0.80, 1.00, 0.99, step=0.01,
        format="%.2f",
        help="Flag audio with a peak amplitude at or above this threshold.",
    )
    silence_percent = st.slider(
        "High-silence threshold (%)", 0, 100, 50, step=5,
        help="Warn when at least this percentage of a clip is silent.",
    )

meta_df: pd.DataFrame | None = None
audio_dir_path: Path | None = None

if mode == "Load Built-in Sample Dataset":
    sample_root = Path(tempfile.gettempdir()) / "mdc_audit_sample"
    if not (sample_root / "validated.tsv").exists():
        create_sample_dataset(sample_root)
    meta_df = load_metadata_tsv(sample_root / "validated.tsv")
    audio_dir_path = sample_root / "clips"
    st.sidebar.success("Loaded 24 synthetic MDC clips.")

elif mode == "Upload Metadata TSV/CSV":
    uploaded = st.sidebar.file_uploader("Upload `validated.tsv` or `.csv`", type=["tsv", "csv"])
    if uploaded is not None:
        sep = "\t" if uploaded.name.lower().endswith(".tsv") else ","
        meta_df = adapt_metadata(pd.read_csv(uploaded, sep=sep, low_memory=False))
    local_audio = st.sidebar.text_input("Optional local audio folder path", value="")
    if local_audio.strip():
        candidate = Path(local_audio.strip())
        if candidate.is_dir():
            audio_dir_path = candidate
        else:
            st.sidebar.warning("Audio folder path not found.")

else:
    tsv_input = st.sidebar.text_input("Path to metadata TSV/CSV", value="")
    audio_input = st.sidebar.text_input("Path to audio clips folder", value="")
    if tsv_input.strip() and Path(tsv_input.strip()).is_file():
        meta_df = load_metadata_tsv(tsv_input.strip())
    if audio_input.strip() and Path(audio_input.strip()).is_dir():
        audio_dir_path = Path(audio_input.strip())

if meta_df is None and audio_dir_path is None:
    st.info("Select **Load Built-in Sample Dataset** or provide your Mozilla Data Collective files in the sidebar.")
    st.stop()

meta_result = (
    audit_metadata(meta_df, gender_imbalance_threshold=gender_imbalance_percent / 100)
    if meta_df is not None
    else None
)
audio_result = (
    audit_audio_directory(
        audio_dir_path,
        max_files=max_audio_files,
        metadata=meta_df,
        snr_threshold_db=snr_threshold_db,
        clip_threshold=clipping_threshold,
        silence_warn_ratio=silence_percent / 100,
    )
    if audio_dir_path is not None
    else None
)

# Top KPI row
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Metadata Clips", meta_result.total_clips if meta_result else "N/A")
col2.metric(
    "Unique Speakers",
    meta_result.unique_speakers if (meta_result and meta_result.unique_speakers is not None) else "N/A",
)
col3.metric(
    "Audio Files Scanned", audio_result.files_scanned if audio_result else 0
)
col4.metric(
    "Clipped / High-Silence",
    f"{audio_result.clipped_files} / {audio_result.high_silence_files}" if audio_result else "N/A",
)

# Warnings banner
all_warnings = []
if meta_result:
    all_warnings.extend(meta_result.warnings)
if audio_result:
    all_warnings.extend(audio_result.warnings)

if all_warnings:
    with st.expander(f"⚠️ {len(all_warnings)} Quality & Balance Warning(s)", expanded=True):
        for w in all_warnings:
            st.warning(w)
else:
    st.success("✅ No major demographic or audio quality warnings detected.")

tab_demo, tab_audio, tab_report = st.tabs(
    ["📊 Demographic Balance", "🔊 Audio Health", "📝 Markdown Report"]
)

with tab_demo:
    if meta_result is None:
        st.info("No metadata file loaded.")
    else:
        c1, c2, c3 = st.columns(3)
        with c1:
            if meta_result.gender_distribution:
                fig_g = px.pie(
                    names=list(meta_result.gender_distribution.keys()),
                    values=list(meta_result.gender_distribution.values()),
                    title="Gender Distribution",
                    hole=0.4,
                )
                st.plotly_chart(fig_g, use_container_width=True)
        with c2:
            if meta_result.age_distribution:
                fig_a = px.bar(
                    x=list(meta_result.age_distribution.keys()),
                    y=list(meta_result.age_distribution.values()),
                    title="Age Distribution",
                    labels={"x": "Age Group", "y": "Clips"},
                )
                st.plotly_chart(fig_a, use_container_width=True)
        with c3:
            if meta_result.accent_distribution:
                fig_ac = px.bar(
                    x=list(meta_result.accent_distribution.values()),
                    y=list(meta_result.accent_distribution.keys()),
                    orientation="h",
                    title="Top Accents",
                    labels={"x": "Clips", "y": "Accent"},
                )
                st.plotly_chart(fig_ac, use_container_width=True)

        if meta_df is not None:
            st.subheader("Metadata Preview")
            st.dataframe(meta_df.head(20), use_container_width=True)

with tab_audio:
    if audio_result is None or not audio_result.file_metrics:
        st.info("No audio clips scanned.")
    else:
        audio_df = pd.DataFrame([vars(m) for m in audio_result.file_metrics])
        c1, c2 = st.columns(2)
        with c1:
            fig_dur = px.histogram(
                audio_df, x="duration_sec", nbins=20, title="Clip Duration Distribution (sec)"
            )
            st.plotly_chart(fig_dur, use_container_width=True)
        with c2:
            fig_sil = px.histogram(
                audio_df, x="silence_ratio", nbins=20, title="Silence Ratio Distribution"
            )
            st.plotly_chart(fig_sil, use_container_width=True)

        st.metric("Noisy Clips (SNR below threshold)", audio_result.noisy_files)
        st.subheader("Per-Clip Audio Metrics")
        st.dataframe(audio_df, use_container_width=True)

        # Duration-weighted demographic balance
        if audio_result.gender_duration_hours or audio_result.accent_duration_hours:
            st.divider()
            st.subheader("Duration-Weighted Demographic Balance")

            col_gender, col_accent = st.columns(2)

            with col_gender:
                if audio_result.gender_duration_hours:
                    gender_df = pd.DataFrame(
                        list(audio_result.gender_duration_hours.items()),
                        columns=["Gender", "Hours"],
                    )
                    fig_gender = px.bar(
                        gender_df,
                        x="Gender",
                        y="Hours",
                        title="Audio Hours by Gender",
                        text_auto=".4f",
                    )
                    st.plotly_chart(fig_gender, use_container_width=True)

            with col_accent:
                if audio_result.accent_duration_hours:
                    accent_df = pd.DataFrame(
                        list(audio_result.accent_duration_hours.items()),
                        columns=["Accent", "Hours"],
                    )
                    fig_accent = px.bar(
                        accent_df,
                        x="Accent",
                        y="Hours",
                        title="Audio Hours by Accent",
                        text_auto=".4f",
                    )
                    st.plotly_chart(fig_accent, use_container_width=True)

        st.divider()
        st.subheader("Audio Waveform Visualizer")
        available_clips = sorted(
            path
            for path in audio_dir_path.iterdir()
            if path.is_file() and path.suffix.lower() in {".wav", ".flac", ".ogg", ".mp3"}
        ) if audio_dir_path and audio_dir_path.is_dir() else []


        if available_clips:
            selected_clip = st.selectbox(
                "Select an audio clip",
                available_clips,
                format_func=lambda path: path.name,
                key="audio_waveform_clip_selector",
            )

            try:
                audio_data, sample_rate = sf.read(
                    selected_clip, always_2d=True
                )

                waveform = audio_data.mean(axis=1)

                time_axis = np.arange(len(waveform)) / sample_rate
                fig_wave = go.Figure()

                fig_wave.add_trace(
                    go.Scatter(
                        x=time_axis,
                        y=waveform,
                        mode="lines",
                        name="Amplitude",
                    )
                )

                # Clipping threshold lines
                fig_wave.add_hline(
                    y=0.99,
                    line_dash="dash",
                    line_color="red",
                    annotation_text="+0.99",
                )
                fig_wave.add_hline(
                    y=-0.99,
                    line_dash="dash",
                    line_color="red",
                    annotation_text="-0.99",
                )

                fig_wave.update_layout(
                    title=f"Waveform: {selected_clip.name}",
                    xaxis_title="Time (seconds)",
                    yaxis_title="Amplitude",
                    yaxis={"range":[-1.05, 1.05]},
                    template="plotly_white",
                )

                st.plotly_chart(fig_wave, use_container_width=True)

            except (OSError, RuntimeError, ValueError) as exc:
                st.error(f"Could not load audio clip: {exc}")


        else:
            st.info("No supported audio files found in the audio directory.")

with tab_report:
    md_report = generate_markdown_report(
        dataset_name=dataset_name,
        meta=meta_result,
        audio=audio_result,
        license_name=license_name,
    )
    st.download_button(
        label="⬇️ Download Markdown Report",
        data=md_report,
        file_name="mdc_audit_report.md",
        mime="text/markdown",
    )
    st.markdown(md_report)

    json_report = generate_json_report(
        dataset_name=dataset_name,
        meta=meta_result,
        audio=audio_result,
        license_name=license_name,
    )
    st.download_button(
        label="⬇️ Download JSON Report",
        data=json_report,
        file_name="mdc_audit_report.json",
        mime="application/json",
    )

    csv_report = generate_csv_report(
        dataset_name=dataset_name,
        meta=meta_result,
        audio=audio_result,
        license_name=license_name,
    )
    st.download_button(
        label="⬇️ Download CSV Report",
        data=csv_report,
        file_name="mdc_audit_report.csv",
        mime="text/csv",
    )

    html_report = generate_html_report(
        dataset_name=dataset_name,
        meta=meta_result,
        audio=audio_result,
        license_name=license_name,
    )
    st.download_button(
        label="⬇️ Download HTML Report",
        data=html_report,
        file_name="mdc_audit_report.html",
        mime="text/html",
    )

# --- Side-by-Side Metadata Comparison (Issue #17) ---
def _load_metadata_file(uploaded_file):
    import pandas as pd
    if uploaded_file is None:
        return None
    sep = "\t" if uploaded_file.name.lower().endswith(".tsv") else ","
    return pd.read_csv(uploaded_file, sep=sep)


def _compute_dataset_metrics(df):
    total_clips = len(df)
    speaker_col = next((c for c in ["client_id", "speaker_id", "speaker"] if c in df.columns), None)
    gender_col = next((c for c in ["gender", "sex"] if c in df.columns), None)

    unique_speakers = int(df[speaker_col].nunique(dropna=True)) if speaker_col else 0
    missing_pct = float(df.isna().mean().mean() * 100) if total_clips > 0 else 0.0

    gender_counts = {}
    if gender_col:
        vc = df[gender_col].fillna("missing").astype(str).str.strip().str.lower().value_counts()
        gender_counts = {str(k): int(v) for k, v in vc.items()}

    return {
        "total_clips": total_clips,
        "unique_speakers": unique_speakers,
        "missing_pct": round(missing_pct, 2),
        "gender_counts": gender_counts,
    }


def render_comparison_section():
    import plotly.graph_objects as go
    import streamlit as st

    st.divider()
    st.subheader("Compare Two Datasets (TSV / CSV)")
    col_u1, col_u2 = st.columns(2)
    with col_u1:
        file_a = st.file_uploader("Dataset A (TSV or CSV)", type=["tsv", "csv"], key="cmp_file_a")
    with col_u2:
        file_b = st.file_uploader("Dataset B (TSV or CSV)", type=["tsv", "csv"], key="cmp_file_b")

    if not file_a or not file_b:
        st.info("Upload two metadata TSV/CSV files above to compare them side by side.")
        return

    df_a = _load_metadata_file(file_a)
    df_b = _load_metadata_file(file_b)
    metrics_a = _compute_dataset_metrics(df_a)
    metrics_b = _compute_dataset_metrics(df_b)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"**{file_a.name}**")
        st.metric("Total Clips", f"{metrics_a['total_clips']:,}")
        st.metric("Unique Speakers", f"{metrics_a['unique_speakers']:,}")
        st.metric("Missing Metadata", f"{metrics_a['missing_pct']:.2f}%")
    with c2:
        st.markdown(f"**{file_b.name}**")
        st.metric("Total Clips", f"{metrics_b['total_clips']:,}", delta=metrics_b["total_clips"] - metrics_a["total_clips"])
        st.metric("Unique Speakers", f"{metrics_b['unique_speakers']:,}", delta=metrics_b["unique_speakers"] - metrics_a["unique_speakers"])
        st.metric("Missing Metadata", f"{metrics_b['missing_pct']:.2f}%", delta=round(metrics_b["missing_pct"] - metrics_a["missing_pct"], 2), delta_color="inverse")

    fig = go.Figure(data=[
        go.Bar(name=file_a.name, x=["Total Clips", "Unique Speakers"], y=[metrics_a["total_clips"], metrics_a["unique_speakers"]]),
        go.Bar(name=file_b.name, x=["Total Clips", "Unique Speakers"], y=[metrics_b["total_clips"], metrics_b["unique_speakers"]]),
    ])
    fig.update_layout(barmode="group", title="Dataset Size Comparison")
    st.plotly_chart(fig, use_container_width=True)

    all_genders = sorted(set(metrics_a["gender_counts"].keys()) | set(metrics_b["gender_counts"].keys()))
    if all_genders:
        g_fig = go.Figure(data=[
            go.Bar(name=file_a.name, x=all_genders, y=[metrics_a["gender_counts"].get(g, 0) for g in all_genders]),
            go.Bar(name=file_b.name, x=all_genders, y=[metrics_b["gender_counts"].get(g, 0) for g in all_genders]),
        ])
        g_fig.update_layout(barmode="group", title="Gender Ratio / Distribution Comparison")
        st.plotly_chart(g_fig, use_container_width=True)


render_comparison_section()
