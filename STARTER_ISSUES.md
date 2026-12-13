# Starter GitHub Issues for WOCS Contributors

Copy these into your GitHub repository's **Issues** tab and add labels (`good first issue`, `enhancement`, `documentation`, `WOCS`).

---

### 1. `[good first issue]` Add JSON and CSV export formats to CLI & Dashboard
- **Description:** Currently `mdc-audit` only exports Markdown reports. Add `--format json` and `--format csv` options in `mdc_audit/cli.py` and download buttons in `app.py`.
- **Labels:** `good first issue`, `enhancement`, `WOCS`

### 2. `[good first issue]` Add Signal-to-Noise Ratio (SNR) estimation to audio audit
- **Description:** Estimate per-clip SNR (dB) in `mdc_audit/auditor.py` and flag noisy clips below a configurable threshold.
- **Labels:** `good first issue`, `enhancement`, `WOCS`

### 3. `[good first issue]` Add speaking-rate (words per second) metric
- **Description:** Join metadata `sentence` word count with audio `duration_sec` to compute words-per-second and flag unusually fast/slow clips.
- **Labels:** `good first issue`, `enhancement`, `WOCS`

### 4. `[good first issue]` Add configurable warning thresholds in Streamlit sidebar
- **Description:** Let users adjust gender imbalance threshold (default `70%`), clipping threshold (`0.99`), and silence threshold (`50%`) from the sidebar in `app.py`.
- **Labels:** `good first issue`, `enhancement`, `WOCS`

### 5. `[good first issue]` Add duplicate sentence & speaker-dominance checks
- **Description:** Detect if a single `client_id` contributes >30% of all clips, or if exact duplicate sentences inflate the dataset.
- **Labels:** `good first issue`, `enhancement`, `WOCS`

### 6. `[enhancement]` Support MDC Spontaneous Speech dataset schema
- **Description:** Add an adapter in `mdc_audit/auditor.py` for Mozilla Data Collective's Spontaneous Speech metadata columns.
- **Labels:** `enhancement`, `WOCS`

### 7. `[enhancement]` Add audio playback preview for flagged clips in Streamlit
- **Description:** In the **Audio Health** tab of `app.py`, let users click and play clipped or high-silence `.wav` files directly with `st.audio()`.
- **Labels:** `enhancement`, `WOCS`

### 8. `[enhancement]` Add GitHub Actions CI workflow (`pytest` + `ruff`)
- **Description:** Add `.github/workflows/ci.yml` to automatically run `ruff check .` and `pytest` on every PR.
- **Labels:** `good first issue`, `WOCS`

### 9. `[documentation]` Add sample audit reports for 3 Mozilla Data Collective languages
- **Description:** Run `mdc-audit` on 3 small open MDC language subsets and add their generated Markdown reports under `examples/reports/`.
- **Labels:** `documentation`, `good first issue`, `WOCS`

### 10. `[documentation]` Add screenshot & demo GIF to `README.md`
- **Description:** Capture screenshots of the Demographic Balance, Audio Health, and Markdown Report tabs and embed them in `README.md`.
- **Labels:** `documentation`, `good first issue`, `WOCS`
