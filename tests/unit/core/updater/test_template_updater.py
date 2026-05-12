from __future__ import annotations

import pytest

from reconciler.core.domain.entities import Cell, Column, Table
from reconciler.core.domain.protocols import FixChange
from reconciler.core.domain.update_specs import TemplateUpdateSpec
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
from reconciler.core.updater.template import TemplateUpdater


def _make_table(col_names: list[str], rows: list[list[object]]) -> Table:
    """Build a Table from column names and row-oriented data."""
    columns: list[Column] = []
    for ci, name in enumerate(col_names):
        cells = tuple(
            Cell(CellPosition(ri, ci), rows[ri][ci]) for ri in range(len(rows))
        )
        columns.append(Column(id=ColumnId(name), cells=cells))
    return Table(id=TableId("T1"), columns=tuple(columns))


class TestTemplateUpdater:
    def test_returns_new_table_and_changes_list(self) -> None:
        table = _make_table(
            ["first_name", "last_name", "full_name"],
            [["John", "Doe", ""]],
        )
        spec = TemplateUpdateSpec(
            table_id=TableId("T1"),
            column="full_name",
            template="{first_name} {last_name}",
        )
        updater = TemplateUpdater()
        new_table, changes = updater.apply(table, spec)
        assert isinstance(new_table, Table)
        assert isinstance(changes, list)

    def test_cross_column_interpolation(self) -> None:
        table = _make_table(
            ["first_name", "last_name", "full_name"],
            [["John", "Doe", ""], ["Jane", "Smith", ""]],
        )
        spec = TemplateUpdateSpec(
            table_id=TableId("T1"),
            column="full_name",
            template="{first_name} {last_name}",
        )
        updater = TemplateUpdater()
        new_table, _ = updater.apply(table, spec)
        full_col = next(c for c in new_table.columns if c.id.value == "full_name")
        assert full_col.cells[0].value == "John Doe"
        assert full_col.cells[1].value == "Jane Smith"

    def test_change_emitted_with_correct_before_and_after(self) -> None:
        table = _make_table(
            ["first_name", "last_name", "full_name"],
            [["John", "Doe", "old value"]],
        )
        spec = TemplateUpdateSpec(
            table_id=TableId("T1"),
            column="full_name",
            template="{first_name} {last_name}",
        )
        updater = TemplateUpdater()
        _, changes = updater.apply(table, spec)
        assert len(changes) == 1
        assert changes[0].before == "old value"
        assert changes[0].after == "John Doe"
        assert changes[0].column_name == "full_name"
        assert changes[0].row_index == 0

    def test_missing_template_key_leaves_cell_unchanged_no_change_emitted(
        self,
    ) -> None:
        """When a template references a missing column, cell stays the same and no change is emitted."""
        table = _make_table(
            ["first_name", "full_name"],
            [["John", "original"]],
        )
        spec = TemplateUpdateSpec(
            table_id=TableId("T1"),
            column="full_name",
            template="{first_name} {last_name}",  # last_name column is absent
        )
        updater = TemplateUpdater()
        new_table, changes = updater.apply(table, spec)
        full_col = next(c for c in new_table.columns if c.id.value == "full_name")
        assert full_col.cells[0].value == "original"
        assert changes == []

    def test_integer_column_values_used_in_template(self) -> None:
        table = _make_table(
            ["year", "label"],
            [[2024, ""]],
        )
        spec = TemplateUpdateSpec(
            table_id=TableId("T1"),
            column="label",
            template="Year: {year}",
        )
        updater = TemplateUpdater()
        new_table, changes = updater.apply(table, spec)
        label_col = next(c for c in new_table.columns if c.id.value == "label")
        assert label_col.cells[0].value == "Year: 2024"
        assert len(changes) == 1

    def test_does_not_mutate_input_table(self) -> None:
        table = _make_table(
            ["first_name", "last_name", "full_name"],
            [["John", "Doe", "unchanged"]],
        )
        spec = TemplateUpdateSpec(
            table_id=TableId("T1"),
            column="full_name",
            template="{first_name} {last_name}",
        )
        updater = TemplateUpdater()
        updater.apply(table, spec)
        original_full_col = next(c for c in table.columns if c.id.value == "full_name")
        assert original_full_col.cells[0].value == "unchanged"

    def test_raises_value_error_when_target_column_not_found(self) -> None:
        table = _make_table(["name"], [["alice"]])
        spec = TemplateUpdateSpec(
            table_id=TableId("T1"),
            column="nonexistent",
            template="{name}",
        )
        updater = TemplateUpdater()
        with pytest.raises(ValueError, match="nonexistent"):
            updater.apply(table, spec)

    def test_no_change_emitted_when_computed_equals_existing(self) -> None:
        table = _make_table(
            ["first_name", "last_name", "full_name"],
            [["John", "Doe", "John Doe"]],  # already correct
        )
        spec = TemplateUpdateSpec(
            table_id=TableId("T1"),
            column="full_name",
            template="{first_name} {last_name}",
        )
        updater = TemplateUpdater()
        _, changes = updater.apply(table, spec)
        assert changes == []

    def test_other_columns_unaffected(self) -> None:
        table = _make_table(
            ["first_name", "last_name", "full_name"],
            [["John", "Doe", ""]],
        )
        spec = TemplateUpdateSpec(
            table_id=TableId("T1"),
            column="full_name",
            template="{first_name} {last_name}",
        )
        updater = TemplateUpdater()
        new_table, _ = updater.apply(table, spec)
        fn_col = next(c for c in new_table.columns if c.id.value == "first_name")
        ln_col = next(c for c in new_table.columns if c.id.value == "last_name")
        assert fn_col.cells[0].value == "John"
        assert ln_col.cells[0].value == "Doe"
