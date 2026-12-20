"""Tests for the CLI version flag and installation diagnostics."""

from types import ModuleType

from typer.testing import CliRunner

from mdc_audit import __version__, cli

runner = CliRunner()
REQUIRED_IMPORTS = ["pandas", "numpy", "soundfile", "librosa", "plotly", "streamlit"]


def test_version_only_prints_package_version(monkeypatch):
    def unexpected_import(name):
        raise AssertionError(f"Unexpected dependency import: {name}")

    monkeypatch.setattr(cli, "import_module", unexpected_import)
    result = runner.invoke(cli.app, ["--version"])

    assert result.exit_code == 0
    assert result.stdout == f"{__version__}\n"


def test_doctor_checks_all_imports(monkeypatch):
    checked = []

    def fake_import(name):
        checked.append(name)
        return ModuleType(name)

    monkeypatch.setattr(cli, "import_module", fake_import)
    result = runner.invoke(cli.app, ["doctor"])

    assert result.exit_code == 0
    assert checked == REQUIRED_IMPORTS
    assert result.stdout.splitlines() == [
        f"mdc-audit {__version__}",
        *(f"[OK] {name}" for name in REQUIRED_IMPORTS),
    ]


def test_doctor_reports_all_import_failures_and_returns_nonzero(monkeypatch):
    checked = []

    def fake_import(name):
        checked.append(name)
        if name == "pandas":
            raise ModuleNotFoundError("No module named 'pandas'")
        if name == "soundfile":
            raise OSError("Native audio library failed to load")
        return ModuleType(name)

    monkeypatch.setattr(cli, "import_module", fake_import)
    result = runner.invoke(cli.app, ["doctor"])

    assert result.exit_code == 1
    assert checked == REQUIRED_IMPORTS
    assert "[FAIL] pandas: ModuleNotFoundError" in result.output
    assert "[FAIL] soundfile: OSError" in result.output
    assert "[OK] streamlit" in result.stdout
