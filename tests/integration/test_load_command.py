from pathlib import Path

import pytest
from typer.testing import CliRunner

from reconciler.cli.main import app

FIXTURES = Path(__file__).parent.parent / "fixtures"
runner = CliRunner()


class TestLoadCommand:
    def test_exits_zero_on_valid_file(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        assert result.exit_code == 0

    def test_shows_sheet_name_in_output(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        assert "Data" in result.output

    def test_exits_nonzero_on_missing_file(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["load", str(tmp_path / "nonexistent.xlsx")])
        assert result.exit_code != 0

    def test_shows_error_message_on_missing_file(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["load", str(tmp_path / "nonexistent.xlsx")])
        assert "error" in result.output.lower() or "not found" in result.output.lower()

    def test_multi_sheet_shows_all_sheet_names(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["load", str(FIXTURES / "multi_sheet.xlsx")])
        assert result.exit_code == 0
        assert "Alpha" in result.output
        assert "Beta" in result.output
        assert "Gamma" in result.output

    def test_creates_session_in_cwd(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        assert (tmp_path / ".reconciler" / "session.json").exists()
