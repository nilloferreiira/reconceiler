from pathlib import Path

import openpyxl
import pytest

from reconciler.core.domain.entities import Cell, Sheet, Workbook
from reconciler.core.domain.value_objects import CellPosition
from reconciler.core.excel.reader import ExcelReader
from reconciler.core.excel.writer import ExcelWriter

FIXTURES = Path(__file__).parent.parent.parent.parent / "fixtures"


def _make_workbook(*sheet_specs: tuple[str, list[list[object]]]) -> Workbook:
    sheets = []
    for name, rows in sheet_specs:
        cells = []
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                cells.append(Cell(position=CellPosition(row=r, col=c), value=value))
        sheets.append(Sheet(name=name, raw_cells=tuple(cells)))
    return Workbook(sheets=tuple(sheets))


class TestExcelWriterOverwrite:
    def test_raises_when_path_exists_and_no_overwrite(self, tmp_path: Path) -> None:
        path = tmp_path / "out.xlsx"
        path.write_bytes(b"")
        with pytest.raises(FileExistsError):
            ExcelWriter().write(_make_workbook(("S", [["a"]])), path)

    def test_writes_when_path_does_not_exist(self, tmp_path: Path) -> None:
        path = tmp_path / "out.xlsx"
        ExcelWriter().write(_make_workbook(("S", [["hello"]])), path)
        assert path.exists()

    def test_overwrites_when_flag_set(self, tmp_path: Path) -> None:
        path = tmp_path / "out.xlsx"
        path.write_bytes(b"placeholder")
        ExcelWriter().write(_make_workbook(("S", [["new"]])), path, overwrite=True)
        wb = openpyxl.load_workbook(path)  # type: ignore[attr-defined]
        assert wb["S"]["A1"].value == "new"


class TestWritesCorrectContent:
    def test_string_and_int_values(self, tmp_path: Path) -> None:
        path = tmp_path / "data.xlsx"
        ExcelWriter().write(_make_workbook(("Data", [["Name", "Age"], ["Alice", 30]])), path)
        wb = openpyxl.load_workbook(path)  # type: ignore[attr-defined]
        ws = wb["Data"]
        assert ws["A1"].value == "Name"
        assert ws["B1"].value == "Age"
        assert ws["A2"].value == "Alice"
        assert ws["B2"].value == 30

    def test_none_written_as_empty_cell(self, tmp_path: Path) -> None:
        path = tmp_path / "none.xlsx"
        ExcelWriter().write(_make_workbook(("S", [["a", None, "b"]])), path)
        wb = openpyxl.load_workbook(path)  # type: ignore[attr-defined]
        assert wb["S"]["B1"].value is None

    def test_preserves_sheet_names_and_order(self, tmp_path: Path) -> None:
        path = tmp_path / "multi.xlsx"
        ExcelWriter().write(
            _make_workbook(("Alpha", [["x"]]), ("Beta", [["y"]]), ("Gamma", [["z"]])), path
        )
        wb = openpyxl.load_workbook(path)  # type: ignore[attr-defined]
        assert wb.sheetnames == ["Alpha", "Beta", "Gamma"]

    def test_non_contiguous_cells_placed_correctly(self, tmp_path: Path) -> None:
        cells = (
            Cell(position=CellPosition(row=0, col=0), value="A"),
            Cell(position=CellPosition(row=0, col=2), value="C"),  # col 1 skipped
        )
        workbook = Workbook(sheets=(Sheet(name="S", raw_cells=cells),))
        path = tmp_path / "gap.xlsx"
        ExcelWriter().write(workbook, path)

        wb = openpyxl.load_workbook(path)  # type: ignore[attr-defined]
        ws = wb["S"]
        assert ws["A1"].value == "A"
        assert ws["B1"].value is None
        assert ws["C1"].value == "C"


class TestRoundTrip:
    def test_simple_one_sheet_round_trip(self, tmp_path: Path) -> None:
        original = ExcelReader().read(FIXTURES / "simple_one_sheet.xlsx")
        path = tmp_path / "out.xlsx"
        ExcelWriter().write(original, path)
        restored = ExcelReader().read(path)

        assert [s.name for s in restored.sheets] == [s.name for s in original.sheets]
        for orig, rest in zip(original.sheets, restored.sheets, strict=True):
            orig_map = {(c.position.row, c.position.col): c.value for c in orig.raw_cells}
            rest_map = {(c.position.row, c.position.col): c.value for c in rest.raw_cells}
            assert orig_map == rest_map

    def test_multi_sheet_round_trip(self, tmp_path: Path) -> None:
        original = ExcelReader().read(FIXTURES / "multi_sheet.xlsx")
        path = tmp_path / "multi.xlsx"
        ExcelWriter().write(original, path)
        restored = ExcelReader().read(path)

        assert [s.name for s in restored.sheets] == [s.name for s in original.sheets]
        for orig, rest in zip(original.sheets, restored.sheets, strict=True):
            orig_map = {(c.position.row, c.position.col): c.value for c in orig.raw_cells}
            rest_map = {(c.position.row, c.position.col): c.value for c in rest.raw_cells}
            assert orig_map == rest_map

    def test_empty_sheet_round_trip(self, tmp_path: Path) -> None:
        original = ExcelReader().read(FIXTURES / "empty.xlsx")
        path = tmp_path / "empty_out.xlsx"
        ExcelWriter().write(original, path)
        restored = ExcelReader().read(path)

        assert len(restored.sheets) == 1
        assert restored.sheets[0].raw_cells == ()
