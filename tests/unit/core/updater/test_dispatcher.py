from __future__ import annotations

from pathlib import Path

import pytest

from reconciler.core.domain.entities import Cell, Column, Table
from reconciler.core.domain.update_specs import (
    AIUpdateSpec,
    LookupUpdateSpec,
    SetUpdateSpec,
    TemplateUpdateSpec,
)
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
from reconciler.core.updater.dispatcher import UpdaterDispatcher


def _make_table() -> Table:
    cells = (Cell(CellPosition(0, 0), "alice"),)
    col = Column(id=ColumnId("name"), cells=cells)
    return Table(id=TableId("T1"), columns=(col,))


class TestUpdaterDispatcher:
    def test_dispatch_set_spec_returns_table_and_changes(self) -> None:
        table = _make_table()
        spec = SetUpdateSpec(table_id=TableId("T1"), column="name", value="bob")
        dispatcher = UpdaterDispatcher()
        new_table, changes = dispatcher.dispatch(table, spec)
        assert isinstance(new_table, Table)
        assert isinstance(changes, list)

    def test_dispatch_set_spec_applies_value(self) -> None:
        table = _make_table()
        spec = SetUpdateSpec(table_id=TableId("T1"), column="name", value="bob")
        dispatcher = UpdaterDispatcher()
        new_table, _ = dispatcher.dispatch(table, spec)
        assert new_table.columns[0].cells[0].value == "bob"

    def test_dispatch_template_spec_returns_table_and_changes(self) -> None:
        cells_fn = (Cell(CellPosition(0, 0), "John"),)
        cells_out = (Cell(CellPosition(0, 1), ""),)
        col_fn = Column(id=ColumnId("first_name"), cells=cells_fn)
        col_out = Column(id=ColumnId("full_name"), cells=cells_out)
        table = Table(id=TableId("T1"), columns=(col_fn, col_out))
        spec = TemplateUpdateSpec(
            table_id=TableId("T1"),
            column="full_name",
            template="{first_name}",
        )
        dispatcher = UpdaterDispatcher()
        new_table, changes = dispatcher.dispatch(table, spec)
        assert isinstance(new_table, Table)
        assert len(changes) == 1

    def test_dispatch_lookup_spec_raises_value_error_without_reader_parser(self) -> None:
        """Without reader/parser, dispatching LookupUpdateSpec raises ValueError."""
        table = _make_table()
        spec = LookupUpdateSpec(
            table_id=TableId("T1"),
            column="name",
            lookup_file=Path("lookup.xlsx"),
            match_on="id",
            take_value="name",
        )
        dispatcher = UpdaterDispatcher()  # no reader / parser
        with pytest.raises(ValueError, match="reader"):
            dispatcher.dispatch(table, spec)

    def test_dispatch_ai_spec_raises_not_implemented(self) -> None:
        table = _make_table()
        spec = AIUpdateSpec(
            table_id=TableId("T1"),
            column="name",
            prompt="Rewrite this",
        )
        dispatcher = UpdaterDispatcher()
        with pytest.raises(NotImplementedError):
            dispatcher.dispatch(table, spec)
