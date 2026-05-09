from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from reconciler.core.application.use_cases.export import ExportResult, ExportUseCase
from reconciler.core.domain.entities import Cell, Column, Sheet, Table, Workbook
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
from reconciler.core.session.exceptions import SessionNotFoundError, StaleSessionError


def _make_workbook() -> Workbook:
    cells = (Cell(CellPosition(0, 0), "Alice"),)
    col = Column(id=ColumnId("Name"), cells=cells)
    table = Table(id=TableId("S_table_0"), columns=(col,))
    _ = table
    sheet = Sheet(name="S", raw_cells=cells)
    return Workbook(sheets=(sheet,))


class TestExportUseCase:
    def _setup(
        self, stale_error: Exception | None = None, file_exists: bool = False
    ) -> tuple[ExportUseCase, MagicMock, MagicMock]:
        workbook = _make_workbook()
        session = MagicMock()
        session.load.return_value = workbook
        if stale_error:
            session.check_stale.side_effect = stale_error

        writer = MagicMock()
        return ExportUseCase(session=session, writer=writer), session, writer

    def test_returns_export_result(self, tmp_path: Path) -> None:
        uc, _, _ = self._setup()
        result = uc.execute(tmp_path / "out.xlsx")
        assert isinstance(result, ExportResult)

    def test_result_contains_output_path(self, tmp_path: Path) -> None:
        uc, _, _ = self._setup()
        out = tmp_path / "out.xlsx"
        result = uc.execute(out)
        assert result.output_path == out

    def test_calls_session_check_stale(self, tmp_path: Path) -> None:
        uc, session, _ = self._setup()
        uc.execute(tmp_path / "out.xlsx")
        session.check_stale.assert_called_once()

    def test_raises_stale_session_error(self, tmp_path: Path) -> None:
        uc, _, _ = self._setup(stale_error=StaleSessionError("stale"))
        with pytest.raises(StaleSessionError):
            uc.execute(tmp_path / "out.xlsx")

    def test_raises_session_not_found_error(self, tmp_path: Path) -> None:
        uc, _, _ = self._setup(stale_error=SessionNotFoundError("missing"))
        with pytest.raises(SessionNotFoundError):
            uc.execute(tmp_path / "out.xlsx")

    def test_calls_writer_with_workbook_and_path(self, tmp_path: Path) -> None:
        uc, session, writer = self._setup()
        out = tmp_path / "out.xlsx"
        uc.execute(out)
        writer.write.assert_called_once_with(session.load.return_value, out, overwrite=False)

    def test_calls_writer_with_overwrite_flag(self, tmp_path: Path) -> None:
        uc, session, writer = self._setup()
        out = tmp_path / "out.xlsx"
        uc.execute(out, overwrite=True)
        writer.write.assert_called_once_with(session.load.return_value, out, overwrite=True)

    def test_propagates_file_exists_error(self, tmp_path: Path) -> None:
        uc, _, writer = self._setup()
        writer.write.side_effect = FileExistsError("already exists")
        with pytest.raises(FileExistsError):
            uc.execute(tmp_path / "out.xlsx")
