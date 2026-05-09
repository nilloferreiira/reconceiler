from pathlib import Path

import pytest
from typer.testing import CliRunner

from reconciler.cli.main import app

FIXTURES = Path(__file__).parent.parent / "fixtures"
runner = CliRunner()


class TestClearCommand:
    def test_exits_zero_even_without_session(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["clear"])
        assert result.exit_code == 0

    def test_removes_session_directory(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        assert (tmp_path / ".reconciler").exists()
        runner.invoke(app, ["clear"])
        assert not (tmp_path / ".reconciler").exists()

    def test_shows_confirmation_message(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["clear"])
        out = result.output.lower()
        assert "clear" in out or "session" in out or "removed" in out

    def test_status_shows_no_session_after_clear(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        runner.invoke(app, ["clear"])
        result = runner.invoke(app, ["status"])
        assert result.exit_code != 0
