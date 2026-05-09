import pytest

from reconciler.core.domain.value_objects import CellPosition, ColumnId, FileHash, TableId


class TestTableId:
    def test_construction_with_valid_string(self) -> None:
        tid = TableId("sheet1_table0")
        assert tid.value == "sheet1_table0"

    def test_equality_same_value(self) -> None:
        assert TableId("a") == TableId("a")

    def test_inequality_different_value(self) -> None:
        assert TableId("a") != TableId("b")

    def test_hashable_usable_in_set(self) -> None:
        s = {TableId("a"), TableId("a"), TableId("b")}
        assert len(s) == 2

    def test_immutable_raises_on_mutation(self) -> None:
        tid = TableId("x")
        with pytest.raises((AttributeError, TypeError)):
            tid.value = "y"  # type: ignore[misc]

    def test_empty_string_raises(self) -> None:
        with pytest.raises(ValueError, match="empty"):
            TableId("")

    def test_whitespace_only_raises(self) -> None:
        with pytest.raises(ValueError, match="empty"):
            TableId("   ")


class TestColumnId:
    def test_construction(self) -> None:
        cid = ColumnId("name")
        assert cid.value == "name"

    def test_equality(self) -> None:
        assert ColumnId("x") == ColumnId("x")

    def test_hashable(self) -> None:
        assert len({ColumnId("a"), ColumnId("a")}) == 1

    def test_immutable(self) -> None:
        cid = ColumnId("x")
        with pytest.raises((AttributeError, TypeError)):
            cid.value = "y"  # type: ignore[misc]

    def test_empty_raises(self) -> None:
        with pytest.raises(ValueError, match="empty"):
            ColumnId("")


class TestCellPosition:
    def test_construction(self) -> None:
        pos = CellPosition(row=0, col=0)
        assert pos.row == 0
        assert pos.col == 0

    def test_equality(self) -> None:
        assert CellPosition(1, 2) == CellPosition(1, 2)

    def test_inequality(self) -> None:
        assert CellPosition(1, 2) != CellPosition(2, 1)

    def test_hashable(self) -> None:
        assert len({CellPosition(0, 0), CellPosition(0, 0)}) == 1

    def test_immutable(self) -> None:
        pos = CellPosition(0, 0)
        with pytest.raises((AttributeError, TypeError)):
            pos.row = 1  # type: ignore[misc]

    def test_negative_row_raises(self) -> None:
        with pytest.raises(ValueError, match="negative"):
            CellPosition(row=-1, col=0)

    def test_negative_col_raises(self) -> None:
        with pytest.raises(ValueError, match="negative"):
            CellPosition(row=0, col=-1)


class TestFileHash:
    def test_construction(self) -> None:
        fh = FileHash("abc123")
        assert fh.value == "abc123"

    def test_equality(self) -> None:
        assert FileHash("x") == FileHash("x")

    def test_hashable(self) -> None:
        assert len({FileHash("a"), FileHash("a")}) == 1

    def test_immutable(self) -> None:
        fh = FileHash("x")
        with pytest.raises((AttributeError, TypeError)):
            fh.value = "y"  # type: ignore[misc]

    def test_empty_raises(self) -> None:
        with pytest.raises(ValueError, match="empty"):
            FileHash("")
