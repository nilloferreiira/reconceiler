from reconciler.core.domain.entities import Cell, Sheet
from reconciler.core.domain.value_objects import CellPosition
from reconciler.core.parsers.table_parser import ExcelTableParser, _build_table


def _make_sheet(name: str, rows: list[list[object]]) -> Sheet:
    cells = [
        Cell(position=CellPosition(row=r, col=c), value=v)
        for r, row in enumerate(rows)
        for c, v in enumerate(row)
    ]
    return Sheet(name=name, raw_cells=tuple(cells))


class TestSingleTable:
    def test_returns_one_table(self) -> None:
        sheet = _make_sheet(
            "S",
            [
                ["Name", "Age", "Score"],
                ["Alice", 30, 95.5],
                ["Bob", 25, 87.0],
            ],
        )
        tables = ExcelTableParser().parse(sheet)
        assert len(tables) == 1

    def test_table_id_uses_sheet_name(self) -> None:
        sheet = _make_sheet(
            "MySheet",
            [
                ["Name", "Age"],
                ["Alice", 30],
            ],
        )
        tables = ExcelTableParser().parse(sheet)
        assert tables[0].id.value.startswith("MySheet")

    def test_column_count_matches_header(self) -> None:
        sheet = _make_sheet(
            "S",
            [
                ["A", "B", "C"],
                [1, 2, 3],
            ],
        )
        tables = ExcelTableParser().parse(sheet)
        assert len(tables[0].columns) == 3

    def test_column_ids_match_header_values(self) -> None:
        sheet = _make_sheet(
            "S",
            [
                ["Name", "Age", "Score"],
                ["Alice", 30, 95.5],
            ],
        )
        col_names = [col.id.value for col in ExcelTableParser().parse(sheet)[0].columns]
        assert col_names == ["Name", "Age", "Score"]

    def test_column_cells_count_matches_data_rows(self) -> None:
        sheet = _make_sheet(
            "S",
            [
                ["Name", "Age"],
                ["Alice", 30],
                ["Bob", 25],
                ["Carol", 22],
            ],
        )
        table = ExcelTableParser().parse(sheet)[0]
        for col in table.columns:
            assert len(col.cells) == 3

    def test_column_cell_values_correct(self) -> None:
        sheet = _make_sheet(
            "S",
            [
                ["Name", "Age"],
                ["Alice", 30],
                ["Bob", 25],
            ],
        )
        table = ExcelTableParser().parse(sheet)[0]
        name_col = next(c for c in table.columns if c.id.value == "Name")
        assert [cell.value for cell in name_col.cells] == ["Alice", "Bob"]

    def test_empty_sheet_returns_empty_list(self) -> None:
        sheet = Sheet(name="Empty", raw_cells=())
        assert ExcelTableParser().parse(sheet) == []


class TestTwoTablesPerSheet:
    def test_two_tables_separated_by_all_none_row(self) -> None:
        sheet = _make_sheet(
            "S",
            [
                ["Name", "Age"],
                ["Alice", 30],
                [None, None],  # separator
                ["Product", "Price"],
                ["Widget", 9.99],
            ],
        )
        assert len(ExcelTableParser().parse(sheet)) == 2

    def test_first_table_columns_correct(self) -> None:
        sheet = _make_sheet(
            "S",
            [
                ["Name", "Age"],
                ["Alice", 30],
                [None, None],
                ["Product", "Price"],
                ["Widget", 9.99],
            ],
        )
        tables = ExcelTableParser().parse(sheet)
        names = [col.id.value for col in tables[0].columns]
        assert names == ["Name", "Age"]

    def test_second_table_columns_correct(self) -> None:
        sheet = _make_sheet(
            "S",
            [
                ["Name", "Age"],
                ["Alice", 30],
                [None, None],
                ["Product", "Price"],
                ["Widget", 9.99],
            ],
        )
        tables = ExcelTableParser().parse(sheet)
        names = [col.id.value for col in tables[1].columns]
        assert names == ["Product", "Price"]


class TestNoDetectableTable:
    def test_all_numeric_sheet_returns_empty(self) -> None:
        sheet = _make_sheet("S", [[1, 2, 3], [4, 5, 6]])
        assert ExcelTableParser().parse(sheet) == []

    def test_segment_without_header_skipped(self) -> None:
        # First segment: all numeric (no header)
        # Second segment: proper header+data
        sheet = _make_sheet(
            "S",
            [
                [1, 2, 3],
                [None, None, None],  # separator
                ["Name", "Age"],
                ["Alice", 30],
            ],
        )
        tables = ExcelTableParser().parse(sheet)
        assert len(tables) == 1
        assert tables[0].columns[0].id.value == "Name"


class TestColumnWithNoneHeader:
    def test_none_header_cell_gets_fallback_name(self) -> None:
        sheet = _make_sheet(
            "S",
            [
                ["Name", None, "Score"],
                ["Alice", "Cat", 95.5],
            ],
        )
        tables = ExcelTableParser().parse(sheet)
        col_names = [col.id.value for col in tables[0].columns]
        assert "Name" in col_names
        assert "Score" in col_names
        assert any("column" in n or "1" in n for n in col_names)

    def test_sparse_row_fills_missing_cell_with_none(self) -> None:
        # Row 2 has no cell for col 1 — parser should fill with None
        cells = (
            Cell(CellPosition(0, 0), "Name"),
            Cell(CellPosition(0, 1), "Age"),
            Cell(CellPosition(1, 0), "Alice"),
            Cell(CellPosition(1, 1), 30),
            Cell(CellPosition(2, 0), "Bob"),  # no col 1 for this row
        )
        sheet = Sheet(name="S", raw_cells=cells)
        tables = ExcelTableParser().parse(sheet)
        age_col = next(c for c in tables[0].columns if c.id.value == "Age")
        assert age_col.cells[1].value is None

    def test_build_table_returns_none_when_header_row_has_no_cells(self) -> None:
        # Defensive: header_row_idx points to a row not in segment
        segment = {0: [Cell(CellPosition(0, 0), "data")]}
        assert _build_table(segment, header_row_idx=99, table_id="t") is None

    def test_duplicate_column_names_deduplicated(self) -> None:
        sheet = _make_sheet(
            "S",
            [
                ["Value", "Value", "Value"],
                [1, 2, 3],
            ],
        )
        tables = ExcelTableParser().parse(sheet)
        col_names = [col.id.value for col in tables[0].columns]
        assert len(set(col_names)) == 3  # all unique
