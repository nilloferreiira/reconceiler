from __future__ import annotations

import pytest

from reconciler.core.domain.entities import Cell, Column, Table
from reconciler.core.domain.protocols import FixChange
from reconciler.core.domain.update_specs import SetUpdateSpec
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
from reconciler.core.updater.set_value import SetValueUpdater


def _make_table(col_names: list[str], rows: list[list[object]]) -> Table:
    """Build a Table from column names and row-oriented data."""
    if not col_names:
        return Table(id=TableId("T1"), columns=())
    num_cols = len(col_names)
    columns: list[Column] = []
    for ci, name in enumerate(col_names):
        cells = tuple(
            Cell(CellPosition(ri, ci), rows[ri][ci]) for ri in range(len(rows))
        )
        columns.append(Column(id=ColumnId(name), cells=cells))
    return Table(id=TableId("T1"), columns=tuple(columns))


class TestSetValueUpdater:
    def test_returns_new_table_and_changes_list(self) -> None:
        table = _make_table(["name"], [["alice"], ["bob"]])
        spec = SetUpdateSpec(table_id=TableId("T1"), column="name", value="fixed")
        updater = SetValueUpdater()
        new_table, changes = updater.apply(table, spec)
        assert isinstance(new_table, Table)
        assert isinstance(changes, list)

    def test_all_cells_in_column_set_to_value(self) -> None:
        table = _make_table(["name"], [["alice"], ["bob"], ["carol"]])
        spec = SetUpdateSpec(table_id=TableId("T1"), column="name", value="UPDATED")
        updater = SetValueUpdater()
        new_table, _ = updater.apply(table, spec)
        col = new_table.columns[0]
        assert all(cell.value == "UPDATED" for cell in col.cells)

    def test_emits_change_per_modified_cell(self) -> None:
        table = _make_table(["name"], [["alice"], ["bob"]])
        spec = SetUpdateSpec(table_id=TableId("T1"), column="name", value="X")
        updater = SetValueUpdater()
        _, changes = updater.apply(table, spec)
        assert len(changes) == 2
        assert all(isinstance(c, FixChange) for c in changes)

    def test_change_has_correct_before_and_after(self) -> None:
        table = _make_table(["name"], [["alice"]])
        spec = SetUpdateSpec(table_id=TableId("T1"), column="name", value="bob")
        updater = SetValueUpdater()
        _, changes = updater.apply(table, spec)
        assert changes[0].before == "alice"
        assert changes[0].after == "bob"
        assert changes[0].column_name == "name"
        assert changes[0].row_index == 0

    def test_no_change_emitted_when_value_already_equals_new(self) -> None:
        """If a cell already holds the target value, no FixChange should be emitted."""
        table = _make_table(["score"], [[42], [42]])
        spec = SetUpdateSpec(table_id=TableId("T1"), column="score", value=42)
        updater = SetValueUpdater()
        _, changes = updater.apply(table, spec)
        assert changes == []

    def test_does_not_mutate_input_table(self) -> None:
        table = _make_table(["name"], [["alice"]])
        original_value = table.columns[0].cells[0].value
        spec = SetUpdateSpec(table_id=TableId("T1"), column="name", value="changed")
        updater = SetValueUpdater()
        updater.apply(table, spec)
        assert table.columns[0].cells[0].value == original_value

    def test_raises_value_error_when_column_not_found(self) -> None:
        table = _make_table(["name"], [["alice"]])
        spec = SetUpdateSpec(table_id=TableId("T1"), column="nonexistent", value="X")
        updater = SetValueUpdater()
        with pytest.raises(ValueError, match="nonexistent"):
            updater.apply(table, spec)

    def test_other_columns_unaffected(self) -> None:
        table = _make_table(["name", "age"], [["alice", 30], ["bob", 25]])
        spec = SetUpdateSpec(table_id=TableId("T1"), column="name", value="NEW")
        updater = SetValueUpdater()
        new_table, _ = updater.apply(table, spec)
        age_col = next(c for c in new_table.columns if c.id.value == "age")
        assert age_col.cells[0].value == 30
        assert age_col.cells[1].value == 25

    def test_partial_no_op_only_emits_changes_for_differing_cells(self) -> None:
        table = _make_table(["status"], [["active"], ["inactive"], ["active"]])
        spec = SetUpdateSpec(table_id=TableId("T1"), column="status", value="active")
        updater = SetValueUpdater()
        new_table, changes = updater.apply(table, spec)
        # Only the "inactive" row at index 1 should produce a change
        assert len(changes) == 1
        assert changes[0].row_index == 1
        assert changes[0].before == "inactive"
        assert changes[0].after == "active"
