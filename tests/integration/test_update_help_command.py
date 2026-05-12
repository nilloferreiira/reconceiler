from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from reconciler.cli.main import app

# Note: mix_stderr=False is not supported in Typer 0.25.1; output mixes stdout+stderr.
runner = CliRunner()


class TestUpdateHelpCommand:
    def test_update_help_exits_zero(self) -> None:
        result = runner.invoke(app, ["update", "--help"])
        assert result.exit_code == 0

    def test_update_help_lists_set_subcommand(self) -> None:
        result = runner.invoke(app, ["update", "--help"])
        assert "set" in result.output

    def test_update_help_lists_template_subcommand(self) -> None:
        result = runner.invoke(app, ["update", "--help"])
        assert "template" in result.output

    def test_update_help_lists_lookup_subcommand(self) -> None:
        result = runner.invoke(app, ["update", "--help"])
        assert "lookup" in result.output

    def test_update_help_lists_ai_subcommand(self) -> None:
        result = runner.invoke(app, ["update", "--help"])
        assert "ai" in result.output
