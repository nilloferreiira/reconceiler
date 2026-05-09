from reconciler.core.domain.entities import Cell, Column, Table
from reconciler.core.domain.issues import IssueSeverity, IssueType
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
from reconciler.core.validators.text_inconsistencies import TextInconsistenciesValidator

_TABLE_ID = TableId("t1")


def _col(col_id: str, *values: object) -> Column:
    cells = tuple(Cell(position=CellPosition(row=i, col=0), value=v) for i, v in enumerate(values))
    return Column(id=ColumnId(col_id), cells=cells)


def _table(*columns: Column) -> Table:
    return Table(id=_TABLE_ID, columns=columns)


class TestNoIssues:
    def test_clean_strings_no_issues(self) -> None:
        table = _table(_col("Name", "Alice", "Bob", "Carol"))
        assert TextInconsistenciesValidator().validate(table) == []

    def test_numeric_values_skipped(self) -> None:
        table = _table(_col("Score", 1, 2, 3))
        assert TextInconsistenciesValidator().validate(table) == []

    def test_none_values_skipped(self) -> None:
        table = _table(_col("Name", None, None))
        assert TextInconsistenciesValidator().validate(table) == []

    def test_empty_table_no_issues(self) -> None:
        table = Table(id=_TABLE_ID, columns=())
        assert TextInconsistenciesValidator().validate(table) == []


class TestLeadingTrailingSpaces:
    def test_leading_space_detected(self) -> None:
        table = _table(_col("Name", " Alice", "Bob"))
        issues = TextInconsistenciesValidator().validate(table)
        assert len(issues) == 1

    def test_trailing_space_detected(self) -> None:
        table = _table(_col("Name", "Alice ", "Bob"))
        issues = TextInconsistenciesValidator().validate(table)
        assert len(issues) == 1

    def test_both_sides_space_detected(self) -> None:
        table = _table(_col("Name", "  Alice  ", "Bob"))
        issues = TextInconsistenciesValidator().validate(table)
        assert len(issues) == 1

    def test_issue_severity_is_warning(self) -> None:
        table = _table(_col("Name", " Alice"))
        issues = TextInconsistenciesValidator().validate(table)
        assert issues[0].severity == IssueSeverity.WARNING

    def test_issue_type_is_text_inconsistency(self) -> None:
        table = _table(_col("Name", " Alice"))
        issues = TextInconsistenciesValidator().validate(table)
        assert issues[0].type == IssueType.TEXT_INCONSISTENCY

    def test_issue_has_row_index(self) -> None:
        table = _table(_col("Name", "Alice", " Bob"))
        issues = TextInconsistenciesValidator().validate(table)
        assert issues[0].row_index == 1

    def test_issue_has_column_id(self) -> None:
        table = _table(_col("City", " Paris"))
        issues = TextInconsistenciesValidator().validate(table)
        assert issues[0].column_id == ColumnId("City")


class TestInternalDoubleSpaces:
    def test_double_internal_space_detected(self) -> None:
        table = _table(_col("Name", "Alice  Smith", "Bob Jones"))
        issues = TextInconsistenciesValidator().validate(table)
        assert len(issues) == 1

    def test_single_internal_space_ok(self) -> None:
        table = _table(_col("Name", "Alice Smith", "Bob Jones"))
        assert TextInconsistenciesValidator().validate(table) == []


class TestCapitalizationInconsistencies:
    def test_same_value_different_case_detected(self) -> None:
        # "joão" and "João" appear in the same column → inconsistency
        table = _table(_col("Name", "joão", "João"))
        issues = TextInconsistenciesValidator().validate(table)
        assert len(issues) > 0

    def test_all_same_case_no_issues(self) -> None:
        table = _table(_col("Name", "alice", "alice", "alice"))
        assert TextInconsistenciesValidator().validate(table) == []

    def test_all_different_values_no_cap_issue(self) -> None:
        table = _table(_col("Name", "Alice", "Bob", "Carol"))
        assert TextInconsistenciesValidator().validate(table) == []

    def test_capitalization_issue_type_is_text_inconsistency(self) -> None:
        table = _table(_col("Name", "alice", "Alice"))
        issues = TextInconsistenciesValidator().validate(table)
        assert all(i.type == IssueType.TEXT_INCONSISTENCY for i in issues)


class TestMixed:
    def test_multiple_issues_in_one_column(self) -> None:
        table = _table(_col("Name", " Alice", "Bob  Smith"))
        issues = TextInconsistenciesValidator().validate(table)
        assert len(issues) >= 2

    def test_never_raises_on_unexpected_types(self) -> None:
        table = _table(_col("X", object(), [], {}))
        issues = TextInconsistenciesValidator().validate(table)
        assert isinstance(issues, list)
