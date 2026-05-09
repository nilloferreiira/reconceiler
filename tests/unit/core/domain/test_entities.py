import pytest

from reconciler.core.domain.entities import Cell, Column, Sheet, Table, Workbook
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId


class TestCell:
    def test_construction_with_value(self) -> None:
        cell = Cell(position=CellPosition(0, 0), value="hello")
        assert cell.value == "hello"
        assert cell.position == CellPosition(0, 0)

    def test_construction_with_none_value(self) -> None:
        cell = Cell(position=CellPosition(0, 0), value=None)
        assert cell.value is None

    def test_equality(self) -> None:
        pos = CellPosition(0, 0)
        assert Cell(pos, "a") == Cell(pos, "a")

    def test_inequality_different_value(self) -> None:
        pos = CellPosition(0, 0)
        assert Cell(pos, "a") != Cell(pos, "b")

    def test_hashable(self) -> None:
        pos = CellPosition(0, 0)
        s = {Cell(pos, "a"), Cell(pos, "a")}
        assert len(s) == 1

    def test_immutable(self) -> None:
        cell = Cell(CellPosition(0, 0), "x")
        with pytest.raises((AttributeError, TypeError)):
            cell.value = "y"  # type: ignore[misc]


class TestColumn:
    def _make_cells(self, values: list[str | None]) -> tuple[Cell, ...]:
        return tuple(Cell(CellPosition(i, 0), v) for i, v in enumerate(values))

    def test_construction(self) -> None:
        cells = self._make_cells(["a", "b"])
        col = Column(id=ColumnId("name"), cells=cells)
        assert col.id == ColumnId("name")
        assert len(col.cells) == 2

    def test_equality(self) -> None:
        cells = self._make_cells(["x"])
        assert Column(ColumnId("a"), cells) == Column(ColumnId("a"), cells)

    def test_immutable(self) -> None:
        cells = self._make_cells(["a"])
        col = Column(ColumnId("x"), cells)
        with pytest.raises((AttributeError, TypeError)):
            col.id = ColumnId("y")  # type: ignore[misc]


class TestTable:
    def _make_table(self, table_id: str = "t1") -> Table:
        cells = (Cell(CellPosition(0, 0), "val"),)
        col = Column(id=ColumnId("col1"), cells=cells)
        return Table(id=TableId(table_id), columns=(col,))

    def test_construction(self) -> None:
        table = self._make_table()
        assert table.id == TableId("t1")
        assert len(table.columns) == 1

    def test_equality(self) -> None:
        assert self._make_table("t") == self._make_table("t")

    def test_inequality(self) -> None:
        assert self._make_table("t1") != self._make_table("t2")

    def test_hashable(self) -> None:
        t = self._make_table()
        assert len({t, t}) == 1

    def test_immutable(self) -> None:
        table = self._make_table()
        with pytest.raises((AttributeError, TypeError)):
            table.id = TableId("other")  # type: ignore[misc]


class TestSheet:
    def _make_sheet(self, name: str = "Sheet1") -> Sheet:
        cells = (Cell(CellPosition(0, 0), "v"),)
        return Sheet(name=name, raw_cells=cells)

    def test_construction(self) -> None:
        sheet = self._make_sheet()
        assert sheet.name == "Sheet1"
        assert len(sheet.raw_cells) == 1

    def test_equality(self) -> None:
        assert self._make_sheet("A") == self._make_sheet("A")

    def test_immutable(self) -> None:
        sheet = self._make_sheet()
        with pytest.raises((AttributeError, TypeError)):
            sheet.name = "other"  # type: ignore[misc]

    def test_empty_name_raises(self) -> None:
        with pytest.raises(ValueError, match="empty"):
            Sheet(name="", raw_cells=())


class TestWorkbook:
    def _make_workbook(self) -> Workbook:
        sheet = Sheet(name="S1", raw_cells=())
        return Workbook(sheets=(sheet,))

    def test_construction(self) -> None:
        wb = self._make_workbook()
        assert len(wb.sheets) == 1

    def test_equality(self) -> None:
        assert self._make_workbook() == self._make_workbook()

    def test_immutable(self) -> None:
        wb = self._make_workbook()
        with pytest.raises((AttributeError, TypeError)):
            wb.sheets = ()  # type: ignore[misc]

    def test_no_sheets_raises(self) -> None:
        with pytest.raises(ValueError, match="sheets"):
            Workbook(sheets=())
