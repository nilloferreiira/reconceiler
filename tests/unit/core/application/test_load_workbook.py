from pathlib import Path
from unittest.mock import MagicMock

import pytest

from reconciler.core.application.use_cases.load_workbook import LoadResult, LoadWorkbookUseCase
from reconciler.core.domain.entities import Cell, Sheet, Workbook
from reconciler.core.domain.value_objects import CellPosition


def _make_workbook(*sheet_names: str) -> Workbook:
    sheets = tuple(
        Sheet(name=name, raw_cells=(Cell(CellPosition(0, 0), name),)) for name in sheet_names
    )
    return Workbook(sheets=sheets)


class TestLoadWorkbookUseCase:
    def _setup(self, workbook: Workbook) -> tuple[LoadWorkbookUseCase, MagicMock, MagicMock]:
        reader = MagicMock()
        reader.read.return_value = workbook
        session = MagicMock()
        return LoadWorkbookUseCase(reader=reader, session=session), reader, session

    def test_returns_load_result(self) -> None:
        uc, _, _ = self._setup(_make_workbook("S"))
        result = uc.execute(Path("f.xlsx"))
        assert isinstance(result, LoadResult)

    def test_calls_reader_with_path(self) -> None:
        wb = _make_workbook("S")
        uc, reader, _ = self._setup(wb)
        path = Path("file.xlsx")
        uc.execute(path)
        reader.read.assert_called_once_with(path)

    def test_saves_workbook_to_session(self) -> None:
        wb = _make_workbook("S")
        uc, _, session = self._setup(wb)
        path = Path("file.xlsx")
        uc.execute(path)
        session.save.assert_called_once_with(wb, [path])

    def test_result_contains_workbook(self) -> None:
        wb = _make_workbook("Alpha", "Beta")
        uc, _, _ = self._setup(wb)
        result = uc.execute(Path("f.xlsx"))
        assert result.workbook is wb

    def test_result_contains_source_path(self) -> None:
        wb = _make_workbook("S")
        uc, _, _ = self._setup(wb)
        path = Path("test.xlsx")
        result = uc.execute(path)
        assert result.source_path == path

    def test_propagates_file_not_found(self) -> None:
        reader = MagicMock()
        reader.read.side_effect = FileNotFoundError("not found")
        session = MagicMock()
        uc = LoadWorkbookUseCase(reader=reader, session=session)
        with pytest.raises(FileNotFoundError):
            uc.execute(Path("missing.xlsx"))
        session.save.assert_not_called()

    def test_does_not_save_when_read_fails(self) -> None:
        reader = MagicMock()
        reader.read.side_effect = ValueError("bad file")
        session = MagicMock()
        uc = LoadWorkbookUseCase(reader=reader, session=session)
        with pytest.raises(ValueError):  # noqa: PT011
            uc.execute(Path("bad.xlsx"))
        session.save.assert_not_called()
