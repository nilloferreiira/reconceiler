from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from reconciler.cli.main import app

FIXTURES = Path(__file__).parent.parent / "fixtures"
# Note: mix_stderr=False is not supported in Typer 0.25.1; output mixes stdout+stderr.
runner = CliRunner()

TABLE_ID = "Data_table_0"


class TestUpdateTemplateCommand:
    def test_exits_with_code_2_without_session(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(
            app,
            [
                "update",
                "template",
                "--table",
                TABLE_ID,
                "--column",
                "Notes",
                "--template",
                "{Name} aged {Age}",
            ],
        )
        assert result.exit_code == 2

    def test_exits_zero_with_valid_template(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(
            app,
            [
                "update",
                "template",
                "--table",
                TABLE_ID,
                "--column",
                "Notes",
                "--template",
                "{Name} aged {Age}",
            ],
        )
        assert result.exit_code == 0

    def test_output_shows_row_column_before_after_headers(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(
            app,
            [
                "update",
                "template",
                "--table",
                TABLE_ID,
                "--column",
                "Notes",
                "--template",
                "{Name} aged {Age}",
            ],
        )
        assert result.exit_code == 0
        # Table headers should appear in output
        output_lower = result.output.lower()
        assert "row" in output_lower
        assert "column" in output_lower
        assert "before" in output_lower
        assert "after" in output_lower

    def test_exits_with_code_2_on_nonexistent_column(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(
            app,
            [
                "update",
                "template",
                "--table",
                TABLE_ID,
                "--column",
                "NonExistent",
                "--template",
                "{Name}",
            ],
        )
        assert result.exit_code == 2


class TestUpdateLookupCommand:
    def test_exits_with_code_2_without_session(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(
            app,
            [
                "update",
                "lookup",
                "--table",
                TABLE_ID,
                "--column",
                "Notes",
                "--lookup-file",
                str(FIXTURES / "simple_one_sheet.xlsx"),
                "--match-on",
                "Name",
                "--take-value",
                "Age",
            ],
        )
        assert result.exit_code == 2

    def test_exits_with_code_2_when_lookup_file_missing(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        missing_file = tmp_path / "nonexistent_lookup.xlsx"
        result = runner.invoke(
            app,
            [
                "update",
                "lookup",
                "--table",
                TABLE_ID,
                "--column",
                "Notes",
                "--lookup-file",
                str(missing_file),
                "--match-on",
                "Name",
                "--take-value",
                "Score",
            ],
        )
        assert result.exit_code == 2

    def test_error_message_when_lookup_file_missing(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        missing_file = tmp_path / "nonexistent_lookup.xlsx"
        result = runner.invoke(
            app,
            [
                "update",
                "lookup",
                "--table",
                TABLE_ID,
                "--column",
                "Notes",
                "--lookup-file",
                str(missing_file),
                "--match-on",
                "Name",
                "--take-value",
                "Score",
            ],
        )
        assert (
            "not found" in result.output.lower()
            or "no such file" in result.output.lower()
            or "error" in result.output.lower()
        )

    def test_exits_zero_with_valid_lookup(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(
            app,
            [
                "update",
                "lookup",
                "--table",
                TABLE_ID,
                "--column",
                "Notes",
                "--lookup-file",
                str(FIXTURES / "simple_one_sheet.xlsx"),
                "--match-on",
                "Name",
                "--take-value",
                "Score",
            ],
        )
        assert result.exit_code == 0
