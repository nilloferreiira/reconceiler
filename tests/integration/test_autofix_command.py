from pathlib import Path

import pytest
from typer.testing import CliRunner

from reconciler.cli.main import app

FIXTURES = Path(__file__).parent.parent / "fixtures"
runner = CliRunner()


class TestAutoFixCommand:
    def test_exits_nonzero_without_session(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["autofix"])
        assert result.exit_code != 0

    def test_shows_error_message_without_session(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["autofix"])
        assert "load" in result.output.lower() or "session" in result.output.lower()

    def test_exits_zero_with_clean_session(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["autofix"])
        assert result.exit_code == 0

    def test_shows_output(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["autofix"])
        assert result.output

    def test_session_updated_after_autofix(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "whitespace_and_case.xlsx")])
        result = runner.invoke(app, ["autofix"])
        assert result.exit_code == 0
        session_file = tmp_path / ".reconciler" / "session.json"
        assert session_file.exists()
