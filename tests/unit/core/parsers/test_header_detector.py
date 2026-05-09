from reconciler.core.domain.entities import Cell, Sheet
from reconciler.core.domain.value_objects import CellPosition
from reconciler.core.parsers.header_detector import HeaderDetector


def _make_sheet(rows: list[list[object]]) -> Sheet:
    cells = [
        Cell(position=CellPosition(row=r, col=c), value=v)
        for r, row in enumerate(rows)
        for c, v in enumerate(row)
    ]
    return Sheet(name="Test", raw_cells=tuple(cells))


class TestHeaderAtRow0:
    def test_strings_then_numeric_data(self) -> None:
        sheet = _make_sheet(
            [
                ["Name", "Age", "Score"],
                ["Alice", 30, 95.5],
                ["Bob", 25, 87.0],
            ]
        )
        assert HeaderDetector().detect(sheet) == 0

    def test_strings_then_mixed_data(self) -> None:
        sheet = _make_sheet(
            [
                ["ID", "Label", "Value"],
                [1, "A", 10.0],
            ]
        )
        assert HeaderDetector().detect(sheet) == 0

    def test_header_with_none_gap_in_middle(self) -> None:
        sheet = _make_sheet(
            [
                ["Name", None, "Score"],
                ["Alice", "Cat A", 95.5],
            ]
        )
        assert HeaderDetector().detect(sheet) == 0

    def test_header_with_boolean_data_below(self) -> None:
        sheet = _make_sheet(
            [
                ["Name", "Active"],
                ["Alice", True],
                ["Bob", False],
            ]
        )
        # Booleans alone don't trigger "numeric" — but first row is all strings
        # and if there's no int/float below, fallback path returns row 0
        result = HeaderDetector().detect(sheet)
        assert result == 0


class TestHeaderAfterTitleRows:
    def test_title_then_header_then_data(self) -> None:
        sheet = _make_sheet(
            [
                ["Report 2024"],  # title — single cell
                [None],  # empty row represented as one None cell
                ["Data Summary"],  # subtitle
                ["Name", "Age", "Score"],  # header
                ["Alice", 30, 95.5],  # data
            ]
        )
        assert HeaderDetector().detect(sheet) == 3

    def test_single_empty_row_before_header(self) -> None:
        sheet = _make_sheet(
            [
                [None, None, None],  # empty row
                ["Name", "Age", "Score"],
                ["Alice", 30, 95.5],
            ]
        )
        assert HeaderDetector().detect(sheet) == 1


class TestNoHeader:
    def test_empty_sheet_returns_none(self) -> None:
        sheet = Sheet(name="Empty", raw_cells=())
        assert HeaderDetector().detect(sheet) is None

    def test_all_numeric_rows_returns_none(self) -> None:
        sheet = _make_sheet(
            [
                [1, 2, 3],
                [4, 5, 6],
            ]
        )
        assert HeaderDetector().detect(sheet) is None

    def test_first_row_already_has_numbers_returns_none(self) -> None:
        # Row 0 has numbers → it's data, no header can be before it
        sheet = _make_sheet(
            [
                [1, "Name", 3],
                ["Alice", "Bob", 4],
            ]
        )
        assert HeaderDetector().detect(sheet) is None

    def test_single_numeric_row_returns_none(self) -> None:
        sheet = _make_sheet([[42]])
        assert HeaderDetector().detect(sheet) is None


class TestEdgeCases:
    def test_single_string_row_is_header(self) -> None:
        # Single row of strings with numeric data below
        sheet = _make_sheet(
            [
                ["Only Header"],
                [42],
            ]
        )
        assert HeaderDetector().detect(sheet) == 0

    def test_header_with_float_values_in_data(self) -> None:
        sheet = _make_sheet(
            [
                ["Product", "Price", "Qty"],
                ["Widget", 9.99, 100],
                ["Gadget", 14.99, 50],
            ]
        )
        assert HeaderDetector().detect(sheet) == 0

    def test_all_string_rows_returns_first(self) -> None:
        # No numeric data — best guess is the first non-empty string row
        sheet = _make_sheet(
            [
                ["Name", "City"],
                ["Alice", "NY"],
                ["Bob", "LA"],
            ]
        )
        assert HeaderDetector().detect(sheet) == 0

    def test_all_boolean_rows_no_strings_returns_none(self) -> None:
        # No numeric rows, no string rows → None
        sheet = _make_sheet(
            [
                [True, False],
                [False, True],
            ]
        )
        assert HeaderDetector().detect(sheet) is None
