from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from reconciler.cli.main import app

FIXTURES = Path(__file__).parent.parent / "fixtures"
# Note: mix_stderr=False is not supported in Typer 0.25.1; output mixes stdout+stderr.
runner = CliRunner()


class TestDescribeCommand:
    def test_exits_with_code_2_without_session(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["describe"])
        assert result.exit_code == 2

    def test_error_message_present_without_session(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["describe"])
        # Error message should mention session or load
        assert "session" in result.output.lower() or "load" in result.output.lower()

    def test_exits_zero_with_loaded_session(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["describe"])
        assert result.exit_code == 0

    def test_output_is_valid_json(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["describe"])
        assert result.exit_code == 0
        parsed = json.loads(result.stdout)
        assert isinstance(parsed, dict)

    def test_json_has_tables_and_session_keys(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["describe"])
        parsed = json.loads(result.stdout)
        assert "tables" in parsed
        assert "session" in parsed

    def test_json_has_status_key(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["describe"])
        parsed = json.loads(result.stdout)
        assert "status" in parsed

    def test_status_is_fresh_after_load(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["describe"])
        parsed = json.loads(result.stdout)
        assert parsed["status"] == "fresh"

    def test_column_names_appear_in_json(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["describe"])
        parsed = json.loads(result.stdout)
        assert len(parsed["tables"]) > 0
        first_table = parsed["tables"][0]
        assert "columns" in first_table
        assert len(first_table["columns"]) > 0
        # Each column must have a name field
        for col in first_table["columns"]:
            assert "name" in col
            assert isinstance(col["name"], str)

    def test_sample_values_is_a_list(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["describe"])
        parsed = json.loads(result.stdout)
        first_table = parsed["tables"][0]
        for col in first_table["columns"]:
            assert "sample_values" in col
            assert isinstance(col["sample_values"], list)

    def test_sample_values_capped_at_five(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["describe"])
        parsed = json.loads(result.stdout)
        for table in parsed["tables"]:
            for col in table["columns"]:
                assert len(col["sample_values"]) <= 5

    def test_table_has_table_id(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["describe"])
        parsed = json.loads(result.stdout)
        for table in parsed["tables"]:
            assert "table_id" in table
            assert isinstance(table["table_id"], str)

    def test_session_has_source_paths_and_created_at(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["describe"])
        parsed = json.loads(result.stdout)
        assert "source_paths" in parsed["session"]
        assert "created_at" in parsed["session"]

    def test_stdout_contains_only_json_on_success(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["describe"])
        # stdout must be parseable as JSON with no leading/trailing noise
        parsed = json.loads(result.stdout)
        assert isinstance(parsed, dict)

    def test_multi_sheet_fixture_produces_multiple_tables(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "multi_sheet.xlsx")])
        result = runner.invoke(app, ["describe"])
        assert result.exit_code == 0
        parsed = json.loads(result.stdout)
        # multi_sheet has more than one sheet, so at least 2 tables expected
        assert len(parsed["tables"]) >= 2

    def test_row_count_is_integer(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["describe"])
        parsed = json.loads(result.stdout)
        for table in parsed["tables"]:
            for col in table["columns"]:
                assert "row_count" in col
                assert isinstance(col["row_count"], int)
