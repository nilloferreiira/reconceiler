from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from reconciler.cli.main import app

FIXTURES = Path(__file__).parent.parent / "fixtures"
# Note: mix_stderr=False is not supported in Typer 0.25.1; output mixes stdout+stderr.
runner = CliRunner()

TABLE_ID = "Data_table_0"


class TestUpdateAiCommand:
    def test_exits_with_code_2_without_anthropic_installed(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """When anthropic is not installed, update ai should exit with code 2."""
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(
            app,
            [
                "update",
                "ai",
                "--table",
                TABLE_ID,
                "--column",
                "Notes",
                "--prompt",
                "Summarize the name",
            ],
        )
        assert result.exit_code == 2

    def test_error_mentions_reconciler_ai_without_anthropic(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Error message should tell user to install reconciler[ai]."""
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(
            app,
            [
                "update",
                "ai",
                "--table",
                TABLE_ID,
                "--column",
                "Notes",
                "--prompt",
                "Summarize the name",
            ],
        )
        assert "reconciler[ai]" in result.output

    def test_exits_with_code_2_without_session(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Without a session, update ai should also exit 2."""
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(
            app,
            [
                "update",
                "ai",
                "--table",
                TABLE_ID,
                "--column",
                "Notes",
                "--prompt",
                "Summarize the name",
            ],
        )
        assert result.exit_code == 2
