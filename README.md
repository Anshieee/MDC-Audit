# 🎙️ MDC Dataset Quality & Bias Auditor (`mdc-audit`)

A fast, deterministic (`No AI`) **CLI & Streamlit dashboard** for auditing **Mozilla Data Collective (MDC)** open speech and language datasets before you train or publish models.

Built for **Winter of Code Social (WOCS)** — designed to be modular, beginner-friendly, and easy for contributors to extend.

**🌐 Live Demo:** https://mdc-audit.streamlit.app

---

## ✨ Features
- **Demographic Balance Audit:** Checks gender, age, accent distributions, unique speaker counts, and missing metadata ratios.
- **Audio Health Check:** Scans `.wav`, `.flac`, `.ogg`, and `.mp3` clips for duration, sample-rate consistency, amplitude clipping, and dead-air/silence ratio.
- **Instant Demo Mode:** Includes a built-in synthetic MDC dataset generator so you can test the dashboard and CLI without downloading gigabytes first.
- **Markdown Report Export:** Generates a clean dataset audit card ready for GitHub READMEs or model cards.

---

## 🚀 3-Step Quickstart

### 1. Clone & Install
```bash
git clone https://github.com/<your-username>/mdc-audit.git
cd mdc-audit
python -m venv .venv
# Windows: .venv\Scripts\activate | macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

### 2. Launch the Web Dashboard
```bash
streamlit run app.py
```
Click **"Load Built-in Sample Dataset"** in the sidebar to see the full audit immediately.

### 3. Or Use the CLI
```bash
# Run on built-in synthetic demo data
mdc-audit demo

# Run on your own Mozilla Data Collective download
mdc-audit run --metadata path/to/validated.tsv --audio-dir path/to/clips --output audit_report.md
```

---

## 📜 Dataset Licensing Note
Mozilla Data Collective hosts datasets under **various licenses** (e.g., CC0, CC-BY, custom community licenses). Always verify the specific dataset's license on [mozilladatacollective.com](https://mozilladatacollective.com) before redistributing data or publishing derivatives.

---

## 🤝 Contributing (WOCS)
We welcome first-time and experienced contributors! Read [CONTRIBUTING.md](CONTRIBUTING.md) and check our open issues labeled `good first issue`.

## 📄 License
This project's source code is licensed under the **MIT License** — see [LICENSE](LICENSE).
