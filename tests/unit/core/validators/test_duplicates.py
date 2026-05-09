from reconciler.core.domain.entities import Cell, Column, Table
from reconciler.core.domain.issues import IssueSeverity, IssueType
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
from reconciler.core.validators.duplicates import DuplicatesValidator

_TABLE_ID = TableId("t1")


def _col(col_id: str, *values: object) -> Column:
    cells = tuple(Cell(position=CellPosition(row=i, col=0), value=v) for i, v in enumerate(values))
    return Column(id=ColumnId(col_id), cells=cells)


def _table(*columns: Column) -> Table:
    return Table(id=_TABLE_ID, columns=columns)


class TestNoDuplicates:
    def test_unique_values_no_issues(self) -> None:
        table = _table(_col("Name", "Alice", "Bob", "Carol"))
        assert DuplicatesValidator().validate(table) == []

    def test_unique_numeric_values_no_issues(self) -> None:
        table = _table(_col("ID", 1, 2, 3))
        assert DuplicatesValidator().validate(table) == []

    def test_empty_column_no_issues(self) -> None:
        table = _table(_col("Name"))
        assert DuplicatesValidator().validate(table) == []

    def test_single_value_no_issues(self) -> None:
        table = _table(_col("Name", "Alice"))
        assert DuplicatesValidator().validate(table) == []


class TestExactDuplicates:
    def test_two_identical_strings_produces_issues(self) -> None:
        table = _table(_col("Name", "Alice", "Alice"))
        issues = DuplicatesValidator().validate(table)
        assert len(issues) > 0

    def test_issue_severity_is_warning(self) -> None:
        table = _table(_col("Name", "Alice", "Alice"))
        issues = DuplicatesValidator().validate(table)
        assert all(i.severity == IssueSeverity.WARNING for i in issues)

    def test_issue_type_is_duplicate(self) -> None:
        table = _table(_col("Name", "Alice", "Alice"))
        issues = DuplicatesValidator().validate(table)
        assert all(i.type == IssueType.DUPLICATE for i in issues)

    def test_issue_has_table_id(self) -> None:
        table = _table(_col("Name", "Alice", "Alice"))
        issues = DuplicatesValidator().validate(table)
        assert all(i.table_id == _TABLE_ID for i in issues)

    def test_issue_has_column_id(self) -> None:
        table = _table(_col("Name", "Alice", "Alice"))
        issues = DuplicatesValidator().validate(table)
        assert all(i.column_id == ColumnId("Name") for i in issues)

    def test_two_duplicates_both_reported(self) -> None:
        table = _table(_col("Name", "Alice", "Bob", "Alice"))
        issues = DuplicatesValidator().validate(table)
        row_indices = {i.row_index for i in issues}
        assert 0 in row_indices
        assert 2 in row_indices

    def test_three_duplicates_all_reported(self) -> None:
        table = _table(_col("Name", "Alice", "Alice", "Alice"))
        issues = DuplicatesValidator().validate(table)
        assert len(issues) == 3

    def test_numeric_duplicates_detected(self) -> None:
        table = _table(_col("ID", 42, 42))
        issues = DuplicatesValidator().validate(table)
        assert len(issues) > 0

    def test_none_values_not_flagged_as_duplicates(self) -> None:
        # None (empty cell) should not be considered a duplicate of another None
        table = _table(_col("Name", None, None, "Alice"))
        issues = DuplicatesValidator().validate(table)
        assert issues == []


class TestCaseInsensitiveDuplicates:
    def test_case_insensitive_flag_detects_mixed_case(self) -> None:
        table = _table(_col("Name", "alice", "Alice"))
        issues = DuplicatesValidator(case_insensitive=True).validate(table)
        assert len(issues) > 0

    def test_case_sensitive_default_ignores_mixed_case(self) -> None:
        table = _table(_col("Name", "alice", "Alice"))
        issues = DuplicatesValidator().validate(table)
        assert issues == []

    def test_case_insensitive_all_same_case_still_detected(self) -> None:
        table = _table(_col("Name", "alice", "alice"))
        issues = DuplicatesValidator(case_insensitive=True).validate(table)
        assert len(issues) > 0

    def test_case_insensitive_does_not_affect_non_strings(self) -> None:
        table = _table(_col("ID", 1, 1))
        issues = DuplicatesValidator(case_insensitive=True).validate(table)
        assert len(issues) > 0


class TestMultipleColumns:
    def test_each_column_checked_independently(self) -> None:
        # Col A has dup, Col B has no dup
        table = _table(_col("A", "x", "x"), _col("B", "p", "q"))
        issues = DuplicatesValidator().validate(table)
        col_ids = {i.column_id for i in issues}
        assert ColumnId("A") in col_ids
        assert ColumnId("B") not in col_ids
