from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from reconciler.core.application.use_cases.describe import DescribeUseCase
from reconciler.core.domain.describe_types import (
    ColumnInfo,
    DescribeResult,
    SessionInfo,
    TableInfo,
)
from reconciler.core.domain.entities import Cell, Column, Sheet, Table, Workbook
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
from reconciler.core.session.exceptions import SessionNotFoundError, StaleSessionError

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_CREATED_AT = "2024-01-01T00:00:00Z"
_SOURCE_PATH = "/data/test.xlsx"


def _make_metadata(source_paths: list[str] | None = None) -> dict:
    return {
        "version": "0.1.0",
        "created_at": _CREATED_AT,
        "source_paths": source_paths or [_SOURCE_PATH],
        "source_hashes": {_SOURCE_PATH: "abc123"},
        "sheets": [],
    }


def _make_column(name: str, values: list) -> Column:
    cells = tuple(Cell(CellPosition(i, 0), v) for i, v in enumerate(values))
    return Column(id=ColumnId(name), cells=cells)


def _make_table(table_id: str, columns: list[Column]) -> Table:
    return Table(id=TableId(table_id), columns=tuple(columns))


def _make_workbook(*tables_per_sheet: list[Table]) -> tuple[Workbook, list[list[Table]]]:
    """Returns a Workbook and the corresponding tables list per sheet."""
    sheets = []
    for i, _tables in enumerate(tables_per_sheet):
        sheet = Sheet(name=f"Sheet{i}", raw_cells=())
        sheets.append(sheet)
    return Workbook(sheets=tuple(sheets)), list(tables_per_sheet)


def _make_simple_workbook() -> tuple[Workbook, list[Table]]:
    col = _make_column("Name", ["Alice", "Bob", None, "Charlie"])
    table = _make_table("Sheet0_table_0", [col])
    sheet = Sheet(name="Sheet0", raw_cells=())
    workbook = Workbook(sheets=(sheet,))
    return workbook, [table]


def _setup(
    tables: list[Table] | None = None,
    stale_raises: Exception | None = None,
    metadata: dict | None = None,
) -> DescribeUseCase:
    workbook, default_tables = _make_simple_workbook()
    resolved_tables = tables if tables is not None else default_tables

    session = MagicMock()
    session.load.return_value = workbook
    session.get_metadata.return_value = metadata or _make_metadata()
    if stale_raises is not None:
        session.check_stale.side_effect = stale_raises

    parser = MagicMock()
    parser.parse.return_value = resolved_tables

    return DescribeUseCase(session=session, parser=parser)


# ---------------------------------------------------------------------------
# Result shape
# ---------------------------------------------------------------------------


class TestDescribeResultShape:
    def test_returns_describe_result_instance(self) -> None:
        uc = _setup()
        result = uc.execute()
        assert isinstance(result, DescribeResult)

    def test_result_has_tables_tuple(self) -> None:
        uc = _setup()
        result = uc.execute()
        assert isinstance(result.tables, tuple)

    def test_result_has_session_info(self) -> None:
        uc = _setup()
        result = uc.execute()
        assert isinstance(result.session, SessionInfo)

    def test_session_info_source_paths(self) -> None:
        uc = _setup(metadata=_make_metadata(source_paths=["/a.xlsx", "/b.xlsx"]))
        result = uc.execute()
        assert result.session.source_paths == ("/a.xlsx", "/b.xlsx")

    def test_session_info_created_at(self) -> None:
        uc = _setup()
        result = uc.execute()
        assert result.session.created_at == _CREATED_AT

    def test_each_table_is_table_info(self) -> None:
        uc = _setup()
        result = uc.execute()
        for ti in result.tables:
            assert isinstance(ti, TableInfo)

    def test_table_info_has_correct_table_id(self) -> None:
        col = _make_column("X", [1, 2])
        table = _make_table("SheetA_table_0", [col])
        uc = _setup(tables=[table])
        result = uc.execute()
        assert result.tables[0].table_id == TableId("SheetA_table_0")

    def test_each_column_is_column_info(self) -> None:
        uc = _setup()
        result = uc.execute()
        for ti in result.tables:
            for ci in ti.columns:
                assert isinstance(ci, ColumnInfo)

    def test_column_info_name(self) -> None:
        col = _make_column("Score", [10, 20])
        table = _make_table("t", [col])
        uc = _setup(tables=[table])
        result = uc.execute()
        assert result.tables[0].columns[0].name == "Score"


# ---------------------------------------------------------------------------
# Row count
# ---------------------------------------------------------------------------


class TestRowCount:
    def test_row_count_matches_number_of_cells(self) -> None:
        col = _make_column("Name", ["A", "B", "C"])
        table = _make_table("t", [col])
        uc = _setup(tables=[table])
        result = uc.execute()
        assert result.tables[0].columns[0].row_count == 3

    def test_row_count_with_none_cells_included(self) -> None:
        # row_count is all cells, including None
        col = _make_column("Name", ["A", None, "C", None])
        table = _make_table("t", [col])
        uc = _setup(tables=[table])
        result = uc.execute()
        assert result.tables[0].columns[0].row_count == 4

    def test_row_count_zero_for_empty_column(self) -> None:
        col = _make_column("Empty", [])
        table = _make_table("t", [col])
        uc = _setup(tables=[table])
        result = uc.execute()
        assert result.tables[0].columns[0].row_count == 0


# ---------------------------------------------------------------------------
# Sample values cap
# ---------------------------------------------------------------------------


class TestSampleValuesCap:
    def test_sample_values_is_tuple(self) -> None:
        col = _make_column("X", [1, 2, 3])
        table = _make_table("t", [col])
        uc = _setup(tables=[table])
        result = uc.execute()
        assert isinstance(result.tables[0].columns[0].sample_values, tuple)

    def test_sample_values_capped_at_five(self) -> None:
        col = _make_column("X", [1, 2, 3, 4, 5, 6, 7, 8])
        table = _make_table("t", [col])
        uc = _setup(tables=[table])
        result = uc.execute()
        assert len(result.tables[0].columns[0].sample_values) <= 5

    def test_sample_values_excludes_none(self) -> None:
        col = _make_column("X", [None, "a", None, "b", None])
        table = _make_table("t", [col])
        uc = _setup(tables=[table])
        result = uc.execute()
        samples = result.tables[0].columns[0].sample_values
        assert None not in samples

    def test_sample_values_empty_when_all_none(self) -> None:
        col = _make_column("X", [None, None, None])
        table = _make_table("t", [col])
        uc = _setup(tables=[table])
        result = uc.execute()
        assert result.tables[0].columns[0].sample_values == ()

    def test_sample_values_fewer_than_five_when_not_enough_data(self) -> None:
        col = _make_column("X", [10, 20])
        table = _make_table("t", [col])
        uc = _setup(tables=[table])
        result = uc.execute()
        assert result.tables[0].columns[0].sample_values == (10, 20)

    def test_sample_values_exactly_five_when_exactly_five_non_none(self) -> None:
        col = _make_column("X", [1, 2, 3, 4, 5])
        table = _make_table("t", [col])
        uc = _setup(tables=[table])
        result = uc.execute()
        assert len(result.tables[0].columns[0].sample_values) == 5

    def test_sample_values_mixed_none_capped(self) -> None:
        # 10 values, 3 are None → 7 non-None, but capped at 5
        col = _make_column("X", [1, None, 2, None, 3, None, 4, 5, 6, 7])
        table = _make_table("t", [col])
        uc = _setup(tables=[table])
        result = uc.execute()
        assert len(result.tables[0].columns[0].sample_values) == 5
        assert None not in result.tables[0].columns[0].sample_values


# ---------------------------------------------------------------------------
# Freshness
# ---------------------------------------------------------------------------


class TestFreshness:
    def test_status_fresh_when_check_stale_does_not_raise(self) -> None:
        uc = _setup()
        result = uc.execute()
        assert result.status == "fresh"

    def test_status_stale_when_stale_session_error(self) -> None:
        uc = _setup(stale_raises=StaleSessionError("file changed"))
        result = uc.execute()
        assert result.status == "stale"

    def test_stale_error_is_not_reraised(self) -> None:
        uc = _setup(stale_raises=StaleSessionError("file changed"))
        # Must not raise
        result = uc.execute()
        assert result is not None

    def test_session_not_found_error_is_reraised(self) -> None:
        uc = _setup(stale_raises=SessionNotFoundError("no session"))
        with pytest.raises(SessionNotFoundError):
            uc.execute()

    def test_status_field_is_literal(self) -> None:
        uc = _setup()
        result = uc.execute()
        assert result.status in ("fresh", "stale")


# ---------------------------------------------------------------------------
# Session / parser interactions
# ---------------------------------------------------------------------------


class TestInteractions:
    def test_calls_get_metadata(self) -> None:
        session = MagicMock()
        session.load.return_value = _make_simple_workbook()[0]
        session.get_metadata.return_value = _make_metadata()
        parser = MagicMock()
        parser.parse.return_value = []
        uc = DescribeUseCase(session=session, parser=parser)
        uc.execute()
        session.get_metadata.assert_called_once()

    def test_calls_check_stale(self) -> None:
        session = MagicMock()
        session.load.return_value = _make_simple_workbook()[0]
        session.get_metadata.return_value = _make_metadata()
        parser = MagicMock()
        parser.parse.return_value = []
        uc = DescribeUseCase(session=session, parser=parser)
        uc.execute()
        session.check_stale.assert_called_once()

    def test_calls_parser_for_each_sheet(self) -> None:
        col = _make_column("X", [1])
        table = _make_table("t", [col])
        sheet1 = Sheet(name="A", raw_cells=())
        sheet2 = Sheet(name="B", raw_cells=())
        workbook = Workbook(sheets=(sheet1, sheet2))

        session = MagicMock()
        session.load.return_value = workbook
        session.get_metadata.return_value = _make_metadata()

        parser = MagicMock()
        parser.parse.return_value = [table]

        uc = DescribeUseCase(session=session, parser=parser)
        uc.execute()
        assert parser.parse.call_count == 2

    def test_tables_from_all_sheets_included(self) -> None:
        col1 = _make_column("A", [1])
        col2 = _make_column("B", [2])
        table1 = _make_table("t1", [col1])
        table2 = _make_table("t2", [col2])

        sheet1 = Sheet(name="S1", raw_cells=())
        sheet2 = Sheet(name="S2", raw_cells=())
        workbook = Workbook(sheets=(sheet1, sheet2))

        session = MagicMock()
        session.load.return_value = workbook
        session.get_metadata.return_value = _make_metadata()

        parser = MagicMock()
        parser.parse.side_effect = [[table1], [table2]]

        uc = DescribeUseCase(session=session, parser=parser)
        result = uc.execute()
        assert len(result.tables) == 2
