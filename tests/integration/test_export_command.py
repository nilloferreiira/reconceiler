from pathlib import Path

import pytest
from typer.testing import CliRunner

from reconciler.cli.main import app
from reconciler.core.excel.reader import ExcelReader

FIXTURES = Path(__file__).parent.parent / "fixtures"
runner = CliRunner()


class TestExportCommand:
    def test_exits_nonzero_without_session(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["export", str(tmp_path / "out.xlsx")])
        assert result.exit_code != 0

    def test_shows_error_message_without_session(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["export", str(tmp_path / "out.xlsx")])
        assert "load" in result.output.lower() or "session" in result.output.lower()

    def test_exits_zero_with_clean_session(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["export", str(tmp_path / "out.xlsx")])
        assert result.exit_code == 0

    def test_output_file_is_created(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        out = tmp_path / "out.xlsx"
        runner.invoke(app, ["export", str(out)])
        assert out.exists()

    def test_output_is_readable_xlsx(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        out = tmp_path / "out.xlsx"
        runner.invoke(app, ["export", str(out)])
        reader = ExcelReader()
        workbook = reader.read(out)
        assert len(workbook.sheets) >= 1

    def test_refuses_overwrite_without_force(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        out = tmp_path / "out.xlsx"
        runner.invoke(app, ["export", str(out)])
        result = runner.invoke(app, ["export", str(out)])
        assert result.exit_code != 0

    def test_overwrite_with_force_flag(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        out = tmp_path / "out.xlsx"
        runner.invoke(app, ["export", str(out)])
        result = runner.invoke(app, ["export", "--force", str(out)])
        assert result.exit_code == 0
