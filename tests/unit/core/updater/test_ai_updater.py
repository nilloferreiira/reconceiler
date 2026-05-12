from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock

import pytest

anthropic = pytest.importorskip(  # noqa: E402
    "anthropic", reason="anthropic not installed — skipping AIUpdater tests"
)

from reconciler.core.domain.entities import Cell, Column, Table  # noqa: E402
from reconciler.core.domain.update_specs import AIUpdateSpec  # noqa: E402
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId  # noqa: E402
from reconciler.core.updater.ai import AIUpdater  # noqa: E402


def _make_table(col_name: str = "name", values: list[Any] = None) -> Table:
    if values is None:
        values = ["alice smith", "bob jones"]
    cells = tuple(Cell(CellPosition(i, 0), v) for i, v in enumerate(values))
    col = Column(id=ColumnId(col_name), cells=cells)
    return Table(id=TableId("T1"), columns=(col,))


def _mock_client(response_values: list[Any]) -> MagicMock:
    mock_client = MagicMock()
    mock_message = MagicMock()
    mock_message.content = [MagicMock(text=json.dumps(response_values))]
    mock_client.messages.create.return_value = mock_message
    return mock_client


class TestAIUpdater:
    def test_calls_api_and_updates_column(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """AIUpdater calls the Anthropic API and replaces column values with the response."""
        table = _make_table()
        spec = AIUpdateSpec(table_id=TableId("T1"), column="name", prompt="Capitalize each name")
        mock_client = _mock_client(["Alice Smith", "Bob Jones"])
        monkeypatch.setattr("reconciler.core.updater.ai.anthropic.Anthropic", lambda: mock_client)

        updater = AIUpdater()
        new_table, changes = updater.apply(table, spec)

        assert isinstance(new_table, Table)
        assert new_table.columns[0].cells[0].value == "Alice Smith"
        assert new_table.columns[0].cells[1].value == "Bob Jones"

    def test_emits_fix_changes_for_modified_cells(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """FixChange is emitted only for cells whose value actually changed."""
        table = _make_table(values=["alice smith", "Bob Jones"])
        spec = AIUpdateSpec(table_id=TableId("T1"), column="name", prompt="Capitalize each name")
        # Second value already correct — no FixChange expected for it
        mock_client = _mock_client(["Alice Smith", "Bob Jones"])
        monkeypatch.setattr("reconciler.core.updater.ai.anthropic.Anthropic", lambda: mock_client)

        updater = AIUpdater()
        new_table, changes = updater.apply(table, spec)

        assert len(changes) == 1
        assert changes[0].before == "alice smith"
        assert changes[0].after == "Alice Smith"
        assert changes[0].column_name == "name"

    def test_raises_value_error_on_response_length_mismatch(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """ValueError with 'mismatch' is raised when API returns wrong number of values."""
        table = _make_table(values=["alice", "bob", "charlie"])
        spec = AIUpdateSpec(table_id=TableId("T1"), column="name", prompt="Uppercase")
        # API returns only 2 values for 3 cells
        mock_client = _mock_client(["ALICE", "BOB"])
        monkeypatch.setattr("reconciler.core.updater.ai.anthropic.Anthropic", lambda: mock_client)

        updater = AIUpdater()
        with pytest.raises(ValueError, match="mismatch"):
            updater.apply(table, spec)

    def test_raises_value_error_for_nonexistent_column(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """ValueError is raised when the target column does not exist in the table."""
        table = _make_table(col_name="name")
        spec = AIUpdateSpec(table_id=TableId("T1"), column="nonexistent", prompt="Do something")
        mock_client = _mock_client(["x"])
        monkeypatch.setattr("reconciler.core.updater.ai.anthropic.Anthropic", lambda: mock_client)

        updater = AIUpdater()
        with pytest.raises(ValueError, match="nonexistent"):
            updater.apply(table, spec)

    def test_api_called_with_correct_model_and_prompt(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The Anthropic API is called with claude-sonnet-4-6 and a prompt containing the values."""
        table = _make_table(values=["hello"])
        spec = AIUpdateSpec(table_id=TableId("T1"), column="name", prompt="Uppercase everything")
        mock_client = _mock_client(["HELLO"])
        monkeypatch.setattr("reconciler.core.updater.ai.anthropic.Anthropic", lambda: mock_client)

        updater = AIUpdater()
        updater.apply(table, spec)

        call_kwargs = mock_client.messages.create.call_args
        assert call_kwargs is not None
        # Model must be claude-sonnet-4-6
        assert call_kwargs.kwargs["model"] == "claude-sonnet-4-6"
        # Prompt content must include the spec prompt and the values
        messages = call_kwargs.kwargs["messages"]
        assert any("Uppercase everything" in msg["content"] for msg in messages)
        assert any("hello" in msg["content"] for msg in messages)

    def test_no_changes_when_values_unchanged(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """No FixChange is emitted when API returns identical values."""
        table = _make_table(values=["Alice", "Bob"])
        spec = AIUpdateSpec(table_id=TableId("T1"), column="name", prompt="Return as-is")
        mock_client = _mock_client(["Alice", "Bob"])
        monkeypatch.setattr("reconciler.core.updater.ai.anthropic.Anthropic", lambda: mock_client)

        updater = AIUpdater()
        new_table, changes = updater.apply(table, spec)

        assert changes == []
        assert new_table.columns[0].cells[0].value == "Alice"
        assert new_table.columns[0].cells[1].value == "Bob"

    def test_returns_immutable_new_table(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """apply() returns a new Table instance; the original table is not mutated."""
        table = _make_table(values=["alice"])
        spec = AIUpdateSpec(table_id=TableId("T1"), column="name", prompt="Capitalize")
        mock_client = _mock_client(["Alice"])
        monkeypatch.setattr("reconciler.core.updater.ai.anthropic.Anthropic", lambda: mock_client)

        updater = AIUpdater()
        new_table, _ = updater.apply(table, spec)

        assert new_table is not table
        # Original table unchanged
        assert table.columns[0].cells[0].value == "alice"
