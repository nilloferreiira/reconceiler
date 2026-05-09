from reconciler.core.domain.entities import Cell, Column, Table
from reconciler.core.domain.issues import IssueSeverity, IssueType
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
from reconciler.core.validators.empty_cells import EmptyCellsValidator

_TABLE_ID = TableId("t1")
_COL_ID = ColumnId("Name")


def _col(col_id: str, *values: object) -> Column:
    cells = tuple(Cell(position=CellPosition(row=i, col=0), value=v) for i, v in enumerate(values))
    return Column(id=ColumnId(col_id), cells=cells)


def _table(*columns: Column) -> Table:
    return Table(id=_TABLE_ID, columns=columns)


class TestEmptyCellsValidator:
    def test_no_issues_when_all_cells_filled(self) -> None:
        table = _table(_col("Name", "Alice", "Bob", "Carol"))
        issues = EmptyCellsValidator().validate(table)
        assert issues == []

    def test_none_value_is_empty(self) -> None:
        table = _table(_col("Name", "Alice", None, "Carol"))
        issues = EmptyCellsValidator().validate(table)
        assert len(issues) == 1

    def test_whitespace_only_is_empty(self) -> None:
        table = _table(_col("Name", "Alice", "   ", "Carol"))
        issues = EmptyCellsValidator().validate(table)
        assert len(issues) == 1

    def test_empty_string_is_empty(self) -> None:
        table = _table(_col("Name", "Alice", "", "Carol"))
        issues = EmptyCellsValidator().validate(table)
        assert len(issues) == 1

    def test_issue_severity_is_warning(self) -> None:
        table = _table(_col("Name", None))
        issues = EmptyCellsValidator().validate(table)
        assert issues[0].severity == IssueSeverity.WARNING

    def test_issue_type_is_empty_cell(self) -> None:
        table = _table(_col("Name", None))
        issues = EmptyCellsValidator().validate(table)
        assert issues[0].type == IssueType.EMPTY_CELL

    def test_issue_includes_table_id(self) -> None:
        table = _table(_col("Name", None))
        issues = EmptyCellsValidator().validate(table)
        assert issues[0].table_id == _TABLE_ID

    def test_issue_includes_column_id(self) -> None:
        table = _table(_col("Name", None))
        issues = EmptyCellsValidator().validate(table)
        assert issues[0].column_id == ColumnId("Name")

    def test_issue_includes_row_index(self) -> None:
        table = _table(_col("Name", "Alice", None, "Carol"))
        issues = EmptyCellsValidator().validate(table)
        assert issues[0].row_index == 1

    def test_multiple_empty_cells_produce_multiple_issues(self) -> None:
        table = _table(_col("Name", None, None, "Carol"))
        issues = EmptyCellsValidator().validate(table)
        assert len(issues) == 2

    def test_multiple_columns_each_checked(self) -> None:
        table = _table(_col("A", None), _col("B", None))
        issues = EmptyCellsValidator().validate(table)
        assert len(issues) == 2

    def test_numeric_zero_is_not_empty(self) -> None:
        table = _table(_col("Score", 0, 1, 2))
        issues = EmptyCellsValidator().validate(table)
        assert issues == []

    def test_boolean_false_is_not_empty(self) -> None:
        table = _table(_col("Active", False, True))
        issues = EmptyCellsValidator().validate(table)
        assert issues == []

    def test_empty_table_no_issues(self) -> None:
        table = Table(id=_TABLE_ID, columns=())
        issues = EmptyCellsValidator().validate(table)
        assert issues == []

    def test_never_raises_on_unexpected_value(self) -> None:
        # Validator must not raise — any value is valid input
        table = _table(_col("X", object(), [], {}))
        issues = EmptyCellsValidator().validate(table)
        assert isinstance(issues, list)
