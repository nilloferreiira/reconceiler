from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from reconciler.core.application.use_cases.autofix import AutoFixResult, AutoFixUseCase
from reconciler.core.domain.entities import Cell, Column, Sheet, Table, Workbook
from reconciler.core.domain.issues import Issue, IssueSeverity, IssueType
from reconciler.core.domain.protocols import FixChange
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
from reconciler.core.session.exceptions import SessionNotFoundError, StaleSessionError


def _make_workbook() -> Workbook:
    cells = (Cell(CellPosition(0, 0), "alice"),)
    col = Column(id=ColumnId("Name"), cells=cells)
    table = Table(id=TableId("S_table_0"), columns=(col,))
    _ = table
    sheet = Sheet(name="S", raw_cells=cells)
    return Workbook(sheets=(sheet,))


def _make_issue() -> Issue:
    return Issue(
        severity=IssueSeverity.WARNING,
        type=IssueType.INCONSISTENT_CAPITALIZATION,
        table_id=TableId("S_table_0"),
        column_id=ColumnId("Name"),
        row_index=0,
        message="capitalization",
    )


def _make_change() -> FixChange:
    return FixChange(
        table_id=TableId("S_table_0"),
        row_index=0,
        column_name="Name",
        before="alice",
        after="Alice",
    )


class TestAutoFixUseCase:
    def _setup(
        self,
        issues: list[Issue] | None = None,
        changes: list[FixChange] | None = None,
        stale_error: Exception | None = None,
    ) -> AutoFixUseCase:
        workbook = _make_workbook()
        session = MagicMock()
        session.load.return_value = workbook
        if stale_error:
            session.check_stale.side_effect = stale_error

        parser = MagicMock()
        col = Column(id=ColumnId("Name"), cells=(Cell(CellPosition(0, 0), "alice"),))
        table = Table(id=TableId("S_table_0"), columns=(col,))
        parser.parse.return_value = [table]

        validator = MagicMock()
        validator.validate.return_value = issues or []

        fixer = MagicMock()
        fixed_col = Column(id=ColumnId("Name"), cells=(Cell(CellPosition(0, 0), "Alice"),))
        fixed_table = Table(id=TableId("S_table_0"), columns=(fixed_col,))
        fixer.fix.return_value = (fixed_table, changes or [])

        return AutoFixUseCase(
            session=session,
            parser=parser,
            validators=[validator],
            fixers=[fixer],
        )

    def test_returns_autofix_result(self) -> None:
        uc = self._setup()
        result = uc.execute()
        assert isinstance(result, AutoFixResult)

    def test_calls_session_check_stale(self) -> None:
        session = MagicMock()
        session.load.return_value = _make_workbook()
        parser = MagicMock()
        parser.parse.return_value = []
        uc = AutoFixUseCase(session=session, parser=parser, validators=[], fixers=[])
        uc.execute()
        session.check_stale.assert_called_once()

    def test_raises_stale_session_error(self) -> None:
        uc = self._setup(stale_error=StaleSessionError("stale"))
        with pytest.raises(StaleSessionError):
            uc.execute()

    def test_raises_session_not_found_error(self) -> None:
        uc = self._setup(stale_error=SessionNotFoundError("missing"))
        with pytest.raises(SessionNotFoundError):
            uc.execute()

    def test_no_changes_when_no_issues(self) -> None:
        uc = self._setup(issues=[])
        result = uc.execute()
        assert result.changes == []

    def test_changes_returned_when_fixers_apply(self) -> None:
        change = _make_change()
        uc = self._setup(issues=[_make_issue()], changes=[change])
        result = uc.execute()
        assert change in result.changes

    def test_saves_updated_workbook_to_session(self) -> None:
        session = MagicMock()
        session.load.return_value = _make_workbook()

        parser = MagicMock()
        col = Column(id=ColumnId("Name"), cells=(Cell(CellPosition(0, 0), "alice"),))
        table = Table(id=TableId("S_table_0"), columns=(col,))
        parser.parse.return_value = [table]

        validator = MagicMock()
        validator.validate.return_value = []

        fixer = MagicMock()
        fixer.fix.return_value = (table, [])

        uc = AutoFixUseCase(session=session, parser=parser, validators=[validator], fixers=[fixer])
        uc.execute()
        session.save.assert_called_once()

    def test_calls_each_fixer_for_each_table(self) -> None:
        session = MagicMock()
        session.load.return_value = _make_workbook()

        parser = MagicMock()
        col = Column(id=ColumnId("Name"), cells=(Cell(CellPosition(0, 0), "alice"),))
        table = Table(id=TableId("S_table_0"), columns=(col,))
        parser.parse.return_value = [table]

        v = MagicMock()
        v.validate.return_value = []

        f1, f2 = MagicMock(), MagicMock()
        f1.fix.return_value = (table, [])
        f2.fix.return_value = (table, [])

        uc = AutoFixUseCase(session=session, parser=parser, validators=[v], fixers=[f1, f2])
        uc.execute()
        f1.fix.assert_called_once_with(table, [])
        f2.fix.assert_called_once_with(table, [])
