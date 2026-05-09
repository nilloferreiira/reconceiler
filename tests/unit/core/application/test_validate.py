from unittest.mock import MagicMock

import pytest

from reconciler.core.application.use_cases.validate import ValidateResult, ValidateUseCase
from reconciler.core.domain.entities import Cell, Column, Sheet, Table, Workbook
from reconciler.core.domain.issues import Issue, IssueSeverity, IssueType
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
from reconciler.core.session.exceptions import SessionNotFoundError, StaleSessionError


def _make_workbook() -> Workbook:
    cells = (Cell(CellPosition(0, 0), "Alice"),)
    col = Column(id=ColumnId("Name"), cells=cells)
    table = Table(id=TableId("S_table_0"), columns=(col,))
    _ = table  # keep for reference
    sheet = Sheet(name="S", raw_cells=cells)
    return Workbook(sheets=(sheet,))


def _make_issue() -> Issue:
    return Issue(
        severity=IssueSeverity.WARNING,
        type=IssueType.EMPTY_CELL,
        table_id=TableId("S_table_0"),
        message="test issue",
    )


class TestValidateUseCase:
    def _setup(
        self, issues: list[Issue] | None = None, stale_error: Exception | None = None
    ) -> ValidateUseCase:
        workbook = _make_workbook()
        session = MagicMock()
        session.load.return_value = workbook
        if stale_error:
            session.check_stale.side_effect = stale_error
        parser = MagicMock()
        col = Column(id=ColumnId("Name"), cells=(Cell(CellPosition(0, 0), "Alice"),))
        table = Table(id=TableId("S_table_0"), columns=(col,))
        parser.parse.return_value = [table]
        validator = MagicMock()
        validator.validate.return_value = issues or []
        return ValidateUseCase(session=session, parser=parser, validators=[validator])

    def test_returns_validate_result(self) -> None:
        uc = self._setup()
        result = uc.execute()
        assert isinstance(result, ValidateResult)

    def test_calls_session_check_stale(self) -> None:
        session = MagicMock()
        session.load.return_value = _make_workbook()
        parser = MagicMock()
        parser.parse.return_value = []
        uc = ValidateUseCase(session=session, parser=parser, validators=[])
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

    def test_no_issues_when_validators_find_nothing(self) -> None:
        uc = self._setup(issues=[])
        result = uc.execute()
        assert result.issues == []

    def test_issues_returned_when_validators_find_problems(self) -> None:
        issue = _make_issue()
        uc = self._setup(issues=[issue])
        result = uc.execute()
        assert issue in result.issues

    def test_calls_parser_for_each_sheet(self) -> None:
        workbook = _make_workbook()
        session = MagicMock()
        session.load.return_value = workbook
        parser = MagicMock()
        parser.parse.return_value = []
        uc = ValidateUseCase(session=session, parser=parser, validators=[])
        uc.execute()
        assert parser.parse.call_count == len(workbook.sheets)

    def test_calls_each_validator_for_each_table(self) -> None:
        workbook = _make_workbook()
        session = MagicMock()
        session.load.return_value = workbook
        parser = MagicMock()
        col = Column(id=ColumnId("Name"), cells=(Cell(CellPosition(0, 0), "Alice"),))
        table = Table(id=TableId("t"), columns=(col,))
        parser.parse.return_value = [table]
        v1, v2 = MagicMock(), MagicMock()
        v1.validate.return_value = []
        v2.validate.return_value = []
        uc = ValidateUseCase(session=session, parser=parser, validators=[v1, v2])
        uc.execute()
        v1.validate.assert_called_once_with(table)
        v2.validate.assert_called_once_with(table)
