from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from reconciler.cli.main import app

FIXTURES = Path(__file__).parent.parent / "fixtures"
# Note: mix_stderr=False is not supported in Typer 0.25.1; output mixes stdout+stderr.
runner = CliRunner()

TABLE_ID = "Data_table_0"
EXISTING_COLUMN = "Name"
NONEXISTENT_COLUMN = "DoesNotExist"


class TestUpdateSetCommand:
    def test_exits_with_code_2_without_session(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(
            app,
            ["update", "set", "--table", TABLE_ID, "--column", EXISTING_COLUMN, "--value", "X"],
        )
        assert result.exit_code == 2

    def test_error_message_present_without_session(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(
            app,
            ["update", "set", "--table", TABLE_ID, "--column", EXISTING_COLUMN, "--value", "X"],
        )
        assert "session" in result.output.lower() or "load" in result.output.lower()

    def test_exits_zero_on_successful_set(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(
            app,
            ["update", "set", "--table", TABLE_ID, "--column", EXISTING_COLUMN, "--value", "Alice"],
        )
        assert result.exit_code == 0

    def test_output_shows_changes_table(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(
            app,
            ["update", "set", "--table", TABLE_ID, "--column", EXISTING_COLUMN, "--value", "Bob"],
        )
        assert result.exit_code == 0
        # Output should mention the column or the value changed
        assert "Name" in result.output or "Bob" in result.output or "Row" in result.output

    def test_exits_with_code_2_on_nonexistent_column(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(
            app,
            [
                "update",
                "set",
                "--table",
                TABLE_ID,
                "--column",
                NONEXISTENT_COLUMN,
                "--value",
                "X",
            ],
        )
        assert result.exit_code == 2

    def test_error_mentions_column_on_nonexistent_column(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(
            app,
            [
                "update",
                "set",
                "--table",
                TABLE_ID,
                "--column",
                NONEXISTENT_COLUMN,
                "--value",
                "X",
            ],
        )
        assert NONEXISTENT_COLUMN in result.output or "column" in result.output.lower()

    def test_no_changes_message_when_value_matches(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """After setting a value, setting same value again yields no changes."""
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        # Set value once
        runner.invoke(
            app,
            [
                "update",
                "set",
                "--table",
                TABLE_ID,
                "--column",
                EXISTING_COLUMN,
                "--value",
                "Same",
            ],
        )
        # Set same value again — should report no changes
        result = runner.invoke(
            app,
            [
                "update",
                "set",
                "--table",
                TABLE_ID,
                "--column",
                EXISTING_COLUMN,
                "--value",
                "Same",
            ],
        )
        assert result.exit_code == 0
        assert "no changes" in result.output.lower()
