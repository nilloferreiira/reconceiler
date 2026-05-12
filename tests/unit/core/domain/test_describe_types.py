"""Tests for DescribeResult hierarchy frozen dataclasses — written BEFORE implementation (TDD)."""

import pytest

from reconciler.core.domain.describe_types import (
    ColumnInfo,
    DescribeResult,
    SessionInfo,
    TableInfo,
)
from reconciler.core.domain.value_objects import TableId


class TestColumnInfo:
    def test_construction(self) -> None:
        col = ColumnInfo(name="age", sample_values=(25, 30, None, 40, 55), row_count=100)
        assert col.name == "age"
        assert col.sample_values == (25, 30, None, 40, 55)
        assert col.row_count == 100

    def test_sample_values_is_tuple(self) -> None:
        col = ColumnInfo(name="x", sample_values=(1, 2), row_count=2)
        assert isinstance(col.sample_values, tuple)

    def test_immutable(self) -> None:
        col = ColumnInfo(name="x", sample_values=(), row_count=0)
        with pytest.raises((AttributeError, TypeError)):
            col.name = "y"  # type: ignore[misc]

    def test_equality(self) -> None:
        a = ColumnInfo(name="x", sample_values=(1,), row_count=1)
        b = ColumnInfo(name="x", sample_values=(1,), row_count=1)
        assert a == b

    def test_hashable(self) -> None:
        col = ColumnInfo(name="x", sample_values=(1, 2), row_count=5)
        assert len({col, col}) == 1

    def test_empty_sample_values_allowed(self) -> None:
        col = ColumnInfo(name="empty_col", sample_values=(), row_count=0)
        assert col.sample_values == ()


class TestTableInfo:
    def test_construction(self) -> None:
        col = ColumnInfo(name="id", sample_values=(1, 2), row_count=10)
        table = TableInfo(table_id=TableId("sheet_0"), columns=(col,))
        assert table.table_id == TableId("sheet_0")
        assert len(table.columns) == 1
        assert table.columns[0] == col

    def test_columns_is_tuple(self) -> None:
        table = TableInfo(table_id=TableId("t"), columns=())
        assert isinstance(table.columns, tuple)

    def test_immutable(self) -> None:
        table = TableInfo(table_id=TableId("t"), columns=())
        with pytest.raises((AttributeError, TypeError)):
            table.table_id = TableId("other")  # type: ignore[misc]

    def test_equality(self) -> None:
        a = TableInfo(table_id=TableId("t"), columns=())
        b = TableInfo(table_id=TableId("t"), columns=())
        assert a == b

    def test_hashable(self) -> None:
        table = TableInfo(table_id=TableId("t"), columns=())
        assert len({table, table}) == 1


class TestSessionInfo:
    def test_construction(self) -> None:
        info = SessionInfo(
            source_paths=("/path/to/file.xlsx",),
            created_at="2026-05-12T10:00:00+00:00",
        )
        assert info.source_paths == ("/path/to/file.xlsx",)
        assert info.created_at == "2026-05-12T10:00:00+00:00"

    def test_source_paths_is_tuple_of_strings(self) -> None:
        info = SessionInfo(source_paths=("a", "b"), created_at="2026-01-01T00:00:00+00:00")
        assert isinstance(info.source_paths, tuple)
        assert all(isinstance(p, str) for p in info.source_paths)

    def test_immutable(self) -> None:
        info = SessionInfo(source_paths=(), created_at="2026-01-01T00:00:00+00:00")
        with pytest.raises((AttributeError, TypeError)):
            info.created_at = "2027-01-01T00:00:00+00:00"  # type: ignore[misc]

    def test_equality(self) -> None:
        a = SessionInfo(source_paths=("f.xlsx",), created_at="2026-01-01T00:00:00+00:00")
        b = SessionInfo(source_paths=("f.xlsx",), created_at="2026-01-01T00:00:00+00:00")
        assert a == b


class TestDescribeResult:
    def _make_session_info(self) -> SessionInfo:
        return SessionInfo(source_paths=("file.xlsx",), created_at="2026-01-01T00:00:00+00:00")

    def test_construction_fresh(self) -> None:
        result = DescribeResult(tables=(), session=self._make_session_info(), status="fresh")
        assert result.status == "fresh"
        assert result.tables == ()

    def test_construction_stale(self) -> None:
        result = DescribeResult(tables=(), session=self._make_session_info(), status="stale")
        assert result.status == "stale"

    def test_tables_is_tuple(self) -> None:
        result = DescribeResult(tables=(), session=self._make_session_info(), status="fresh")
        assert isinstance(result.tables, tuple)

    def test_immutable(self) -> None:
        result = DescribeResult(tables=(), session=self._make_session_info(), status="fresh")
        with pytest.raises((AttributeError, TypeError)):
            result.status = "stale"  # type: ignore[misc]

    def test_equality(self) -> None:
        s = self._make_session_info()
        a = DescribeResult(tables=(), session=s, status="fresh")
        b = DescribeResult(tables=(), session=s, status="fresh")
        assert a == b

    def test_hashable(self) -> None:
        result = DescribeResult(tables=(), session=self._make_session_info(), status="fresh")
        assert len({result, result}) == 1

    def test_with_tables(self) -> None:
        col = ColumnInfo(name="name", sample_values=("Alice", "Bob"), row_count=50)
        table = TableInfo(table_id=TableId("sheet_0"), columns=(col,))
        result = DescribeResult(
            tables=(table,), session=self._make_session_info(), status="fresh"
        )
        assert len(result.tables) == 1
        assert result.tables[0].table_id == TableId("sheet_0")
