from __future__ import annotations

from reconciler.core.autofix.normalize_case import CaseMode, NormalizeCaseAutoFixer
from reconciler.core.domain.entities import Cell, Column, Table
from reconciler.core.domain.issues import Issue, IssueSeverity, IssueType
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId


def _make_table(col_name: str, values: list[object]) -> Table:
    cells = tuple(Cell(CellPosition(i, 0), v) for i, v in enumerate(values))
    col = Column(id=ColumnId(col_name), cells=cells)
    return Table(id=TableId("T_table_0"), columns=(col,))


def _make_issue(col_name: str, row: int) -> Issue:
    return Issue(
        severity=IssueSeverity.WARNING,
        type=IssueType.INCONSISTENT_CAPITALIZATION,
        table_id=TableId("T_table_0"),
        column_id=ColumnId(col_name),
        row_index=row,
        message="capitalization issue",
    )


class TestNormalizeCaseAutoFixer:
    def test_returns_new_table_and_changes(self) -> None:
        table = _make_table("Name", ["alice"])
        issue = _make_issue("Name", 0)
        fixer = NormalizeCaseAutoFixer()
        new_table, changes = fixer.fix(table, [issue])
        assert isinstance(new_table, Table)
        assert isinstance(changes, list)

    def test_title_case_by_default(self) -> None:
        table = _make_table("Name", ["alice"])
        issue = _make_issue("Name", 0)
        fixer = NormalizeCaseAutoFixer()
        new_table, changes = fixer.fix(table, [issue])
        assert new_table.columns[0].cells[0].value == "Alice"

    def test_lowercase_mode(self) -> None:
        table = _make_table("Name", ["ALICE"])
        issue = _make_issue("Name", 0)
        fixer = NormalizeCaseAutoFixer(mode=CaseMode.LOWER)
        new_table, changes = fixer.fix(table, [issue])
        assert new_table.columns[0].cells[0].value == "alice"

    def test_uppercase_mode(self) -> None:
        table = _make_table("Name", ["alice"])
        issue = _make_issue("Name", 0)
        fixer = NormalizeCaseAutoFixer(mode=CaseMode.UPPER)
        new_table, changes = fixer.fix(table, [issue])
        assert new_table.columns[0].cells[0].value == "ALICE"

    def test_ignores_non_string_cells(self) -> None:
        table = _make_table("Age", [42, None, 3.14])
        issues = [_make_issue("Age", i) for i in range(3)]
        fixer = NormalizeCaseAutoFixer()
        new_table, changes = fixer.fix(table, issues)
        assert new_table.columns[0].cells[0].value == 42
        assert new_table.columns[0].cells[1].value is None
        assert new_table.columns[0].cells[2].value == 3.14
        assert changes == []

    def test_no_changes_when_already_consistent(self) -> None:
        table = _make_table("Name", ["Alice"])
        issue = _make_issue("Name", 0)
        fixer = NormalizeCaseAutoFixer()
        new_table, changes = fixer.fix(table, [issue])
        assert new_table.columns[0].cells[0].value == "Alice"
        assert changes == []

    def test_only_fixes_rows_referenced_in_issues(self) -> None:
        table = _make_table("Name", ["alice", "bob"])
        issue = _make_issue("Name", 0)  # only row 0
        fixer = NormalizeCaseAutoFixer()
        new_table, changes = fixer.fix(table, [issue])
        assert new_table.columns[0].cells[0].value == "Alice"
        assert new_table.columns[0].cells[1].value == "bob"  # unchanged

    def test_returns_change_with_before_and_after(self) -> None:
        table = _make_table("Name", ["alice"])
        issue = _make_issue("Name", 0)
        fixer = NormalizeCaseAutoFixer()
        _, changes = fixer.fix(table, [issue])
        assert len(changes) == 1
        assert changes[0].before == "alice"
        assert changes[0].after == "Alice"
        assert changes[0].column_name == "Name"
        assert changes[0].row_index == 0

    def test_does_not_mutate_input_table(self) -> None:
        table = _make_table("Name", ["alice"])
        issue = _make_issue("Name", 0)
        fixer = NormalizeCaseAutoFixer()
        fixer.fix(table, [issue])
        assert table.columns[0].cells[0].value == "alice"

    def test_skips_issues_not_of_capitalization_type(self) -> None:
        table = _make_table("Name", ["alice"])
        issue = Issue(
            severity=IssueSeverity.WARNING,
            type=IssueType.EXTRA_WHITESPACE,
            table_id=TableId("T_table_0"),
            column_id=ColumnId("Name"),
            row_index=0,
            message="whitespace issue",
        )
        fixer = NormalizeCaseAutoFixer()
        new_table, changes = fixer.fix(table, [issue])
        assert new_table.columns[0].cells[0].value == "alice"
        assert changes == []

    def test_skips_issue_with_no_column_id(self) -> None:
        table = _make_table("Name", ["alice"])
        issue = Issue(
            severity=IssueSeverity.WARNING,
            type=IssueType.INCONSISTENT_CAPITALIZATION,
            table_id=TableId("T_table_0"),
            column_id=None,
            row_index=0,
            message="capitalization issue",
        )
        fixer = NormalizeCaseAutoFixer()
        new_table, changes = fixer.fix(table, [issue])
        assert new_table.columns[0].cells[0].value == "alice"
        assert changes == []
