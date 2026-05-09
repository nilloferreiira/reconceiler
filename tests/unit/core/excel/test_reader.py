from pathlib import Path

import numpy as np
import pytest

from reconciler.core.domain.entities import Workbook
from reconciler.core.excel.exceptions import InvalidFileError
from reconciler.core.excel.reader import ExcelReader, cell_value_to_python

FIXTURES = Path(__file__).parent.parent.parent.parent / "fixtures"


class TestCellValueToPython:
    def test_nan_float_becomes_none(self) -> None:
        assert cell_value_to_python(float("nan")) is None

    def test_numpy_int_becomes_python_int(self) -> None:
        result = cell_value_to_python(np.int64(42))
        assert result == 42
        assert type(result) is int

    def test_numpy_float_becomes_python_float(self) -> None:
        result = cell_value_to_python(np.float64(3.14))
        assert abs(result - 3.14) < 1e-9
        assert type(result) is float

    def test_numpy_bool_becomes_python_bool(self) -> None:
        result = cell_value_to_python(np.bool_(True))
        assert result is True
        assert type(result) is bool

    def test_python_string_passthrough(self) -> None:
        assert cell_value_to_python("hello") == "hello"

    def test_none_passthrough(self) -> None:
        assert cell_value_to_python(None) is None


class TestExcelReaderInvalidPath:
    def test_nonexistent_path_raises_file_not_found(self, tmp_path: Path) -> None:
        reader = ExcelReader()
        with pytest.raises(FileNotFoundError):
            reader.read(tmp_path / "missing.xlsx")

    def test_non_xlsx_file_raises_invalid_file_error(self, tmp_path: Path) -> None:
        f = tmp_path / "data.csv"
        f.write_text("a,b,c")
        reader = ExcelReader()
        with pytest.raises(InvalidFileError):
            reader.read(f)

    def test_txt_file_raises_invalid_file_error(self, tmp_path: Path) -> None:
        f = tmp_path / "data.txt"
        f.write_text("hello")
        reader = ExcelReader()
        with pytest.raises(InvalidFileError):
            reader.read(f)


class TestSimpleOneSheet:
    @pytest.fixture
    def workbook(self) -> Workbook:
        return ExcelReader().read(FIXTURES / "simple_one_sheet.xlsx")

    def test_returns_workbook(self, workbook: Workbook) -> None:
        assert isinstance(workbook, Workbook)

    def test_has_one_sheet(self, workbook: Workbook) -> None:
        assert len(workbook.sheets) == 1

    def test_sheet_name(self, workbook: Workbook) -> None:
        assert workbook.sheets[0].name == "Data"

    def test_has_expected_rows(self, workbook: Workbook) -> None:
        sheet = workbook.sheets[0]
        row_indices = {cell.position.row for cell in sheet.raw_cells}
        assert len(row_indices) == 11  # 1 header + 10 data rows

    def test_has_five_columns(self, workbook: Workbook) -> None:
        sheet = workbook.sheets[0]
        col_indices = {cell.position.col for cell in sheet.raw_cells}
        assert len(col_indices) == 5

    def test_header_row_values(self, workbook: Workbook) -> None:
        sheet = workbook.sheets[0]
        row0 = sorted(
            [c for c in sheet.raw_cells if c.position.row == 0],
            key=lambda c: c.position.col,
        )
        assert row0[0].value == "Name"
        assert row0[1].value == "Age"


class TestMultiSheet:
    @pytest.fixture
    def workbook(self) -> Workbook:
        return ExcelReader().read(FIXTURES / "multi_sheet.xlsx")

    def test_has_three_sheets(self, workbook: Workbook) -> None:
        assert len(workbook.sheets) == 3

    def test_sheet_names(self, workbook: Workbook) -> None:
        names = [s.name for s in workbook.sheets]
        assert "Alpha" in names
        assert "Beta" in names
        assert "Gamma" in names

    def test_each_sheet_has_cells(self, workbook: Workbook) -> None:
        for sheet in workbook.sheets:
            assert len(sheet.raw_cells) > 0


class TestEmptyWorkbook:
    @pytest.fixture
    def workbook(self) -> Workbook:
        return ExcelReader().read(FIXTURES / "empty.xlsx")

    def test_has_one_sheet(self, workbook: Workbook) -> None:
        assert len(workbook.sheets) == 1

    def test_sheet_has_no_cells(self, workbook: Workbook) -> None:
        assert workbook.sheets[0].raw_cells == ()


class TestCellValueTypes:
    def test_reads_string_values(self, tmp_path: Path) -> None:
        import openpyxl

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Sheet1"  # type: ignore[union-attr]
        ws["A1"] = "hello"  # type: ignore[union-attr]
        path = tmp_path / "str.xlsx"
        wb.save(path)

        workbook = ExcelReader().read(path)
        cell = workbook.sheets[0].raw_cells[0]
        assert cell.value == "hello"

    def test_reads_integer_values(self, tmp_path: Path) -> None:
        import openpyxl

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Sheet1"  # type: ignore[union-attr]
        ws["A1"] = 42  # type: ignore[union-attr]
        path = tmp_path / "int.xlsx"
        wb.save(path)

        workbook = ExcelReader().read(path)
        cell = workbook.sheets[0].raw_cells[0]
        assert cell.value == 42

    def test_reads_none_for_empty_cell(self, tmp_path: Path) -> None:
        import openpyxl

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Sheet1"  # type: ignore[union-attr]
        # Put data in A1 and C1, leave B1 empty — forces pandas to include the gap
        ws["A1"] = "left"  # type: ignore[union-attr]
        ws["C1"] = "right"  # type: ignore[union-attr]
        path = tmp_path / "none.xlsx"
        wb.save(path)

        workbook = ExcelReader().read(path)
        row0_cells = sorted(
            [c for c in workbook.sheets[0].raw_cells if c.position.row == 0],
            key=lambda c: c.position.col,
        )
        # col 0 = "left", col 1 = None (gap), col 2 = "right"
        assert row0_cells[1].value is None
