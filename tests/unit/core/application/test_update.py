from __future__ import annotations

from unittest.mock import MagicMock, call

import pytest

from reconciler.core.application.use_cases.update import UpdateResult, UpdateUseCase
from reconciler.core.domain.entities import Cell, Column, Sheet, Table, Workbook
from reconciler.core.domain.protocols import FixChange
from reconciler.core.domain.update_specs import SetUpdateSpec, TemplateUpdateSpec
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
from reconciler.core.session.exceptions import SessionNotFoundError, StaleSessionError


def _make_workbook(table_id: str = "S_table_0") -> Workbook:
    cells = (Cell(CellPosition(0, 0), "alice"),)
    col = Column(id=ColumnId("name"), cells=cells)
    table = Table(id=TableId(table_id), columns=(col,))
    _ = table
    sheet = Sheet(name="S", raw_cells=cells)
    return Workbook(sheets=(sheet,))


def _make_table(table_id: str = "S_table_0") -> Table:
    cells = (Cell(CellPosition(0, 0), "alice"),)
    col = Column(id=ColumnId("name"), cells=cells)
    return Table(id=TableId(table_id), columns=(col,))


def _make_change(table_id: str = "S_table_0") -> FixChange:
    return FixChange(
        table_id=TableId(table_id),
        row_index=0,
        column_name="name",
        before="alice",
        after="UPDATED",
    )


class TestUpdateUseCase:
    def _setup(
        self,
        spec: SetUpdateSpec | TemplateUpdateSpec | None = None,
        changes: list[FixChange] | None = None,
        stale_error: Exception | None = None,
        table_id: str = "S_table_0",
    ) -> tuple[UpdateUseCase, MagicMock]:
        workbook = _make_workbook(table_id)
        table = _make_table(table_id)

        session = MagicMock()
        session.load.return_value = workbook
        if stale_error:
            session.check_stale.side_effect = stale_error

        parser = MagicMock()
        parser.parse.return_value = [table]

        dispatcher = MagicMock()
        updated_cells = (Cell(CellPosition(0, 0), "UPDATED"),)
        updated_col = Column(id=ColumnId("name"), cells=updated_cells)
        updated_table = Table(id=TableId(table_id), columns=(updated_col,))
        dispatcher.dispatch.return_value = (updated_table, changes or [])

        if spec is None:
            spec = SetUpdateSpec(
                table_id=TableId(table_id),
                column="name",
                value="UPDATED",
            )

        uc = UpdateUseCase(
            session=session,
            parser=parser,
            dispatcher=dispatcher,
            spec=spec,
        )
        return uc, session

    def test_returns_update_result(self) -> None:
        uc, _ = self._setup()
        result = uc.execute()
        assert isinstance(result, UpdateResult)

    def test_result_has_changes_list(self) -> None:
        change = _make_change()
        uc, _ = self._setup(changes=[change])
        result = uc.execute()
        assert isinstance(result.changes, list)

    def test_check_stale_called_before_processing(self) -> None:
        uc, session = self._setup()
        uc.execute()
        session.check_stale.assert_called_once()

    def test_raises_stale_session_error(self) -> None:
        uc, _ = self._setup(stale_error=StaleSessionError("stale"))
        with pytest.raises(StaleSessionError):
            uc.execute()

    def test_raises_session_not_found_error(self) -> None:
        uc, _ = self._setup(stale_error=SessionNotFoundError("missing"))
        with pytest.raises(SessionNotFoundError):
            uc.execute()

    def test_session_save_called_exactly_once(self) -> None:
        uc, session = self._setup()
        uc.execute()
        session.save.assert_called_once()

    def test_changes_propagated_to_result(self) -> None:
        change = _make_change()
        uc, _ = self._setup(changes=[change])
        result = uc.execute()
        assert change in result.changes

    def test_empty_changes_when_no_modification(self) -> None:
        uc, _ = self._setup(changes=[])
        result = uc.execute()
        assert result.changes == []

    def test_dispatcher_called_with_correct_table_and_spec(self) -> None:
        workbook = _make_workbook("S_table_0")
        table = _make_table("S_table_0")
        spec = SetUpdateSpec(
            table_id=TableId("S_table_0"),
            column="name",
            value="UPDATED",
        )

        session = MagicMock()
        session.load.return_value = workbook

        parser = MagicMock()
        parser.parse.return_value = [table]

        dispatcher = MagicMock()
        updated_cells = (Cell(CellPosition(0, 0), "UPDATED"),)
        updated_col = Column(id=ColumnId("name"), cells=updated_cells)
        updated_table = Table(id=TableId("S_table_0"), columns=(updated_col,))
        dispatcher.dispatch.return_value = (updated_table, [])

        uc = UpdateUseCase(session=session, parser=parser, dispatcher=dispatcher, spec=spec)
        uc.execute()

        dispatcher.dispatch.assert_called_once_with(table, spec)

    def test_save_not_called_when_check_stale_raises(self) -> None:
        uc, session = self._setup(stale_error=StaleSessionError("stale"))
        with pytest.raises(StaleSessionError):
            uc.execute()
        session.save.assert_not_called()
