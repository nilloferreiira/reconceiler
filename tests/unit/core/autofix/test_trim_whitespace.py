from __future__ import annotations

from reconciler.core.autofix.trim_whitespace import TrimWhitespaceAutoFixer
from reconciler.core.domain.entities import Cell, Column, Table
from reconciler.core.domain.issues import Issue, IssueSeverity, IssueType
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId


def _make_table(col_name: str, values: list[object]) -> Table:
    cells = tuple(Cell(CellPosition(i, 0), v) for i, v in enumerate(values))
    col = Column(id=ColumnId(col_name), cells=cells)
    return Table(id=TableId("T_table_0"), columns=(col,))


def _make_issue(col_name: str, row: int, itype: IssueType = IssueType.EXTRA_WHITESPACE) -> Issue:
    return Issue(
        severity=IssueSeverity.WARNING,
        type=itype,
        table_id=TableId("T_table_0"),
        column_id=ColumnId(col_name),
        row_index=row,
        message="whitespace issue",
    )


class TestTrimWhitespaceAutoFixer:
    def test_returns_new_table_and_changes(self) -> None:
        table = _make_table("Name", [" Alice "])
        issue = _make_issue("Name", 0)
        fixer = TrimWhitespaceAutoFixer()
        new_table, changes = fixer.fix(table, [issue])
        assert isinstance(new_table, Table)
        assert isinstance(changes, list)

    def test_trims_leading_trailing_whitespace(self) -> None:
        table = _make_table("Name", ["  Alice  "])
        issue = _make_issue("Name", 0)
        fixer = TrimWhitespaceAutoFixer()
        new_table, changes = fixer.fix(table, [issue])
        assert new_table.columns[0].cells[0].value == "Alice"

    def test_collapses_double_internal_spaces(self) -> None:
        table = _make_table("Name", ["Alice  Bob"])
        issue = _make_issue("Name", 0)
        fixer = TrimWhitespaceAutoFixer()
        new_table, changes = fixer.fix(table, [issue])
        assert new_table.columns[0].cells[0].value == "Alice Bob"

    def test_trims_and_collapses_combined(self) -> None:
        table = _make_table("Name", ["  Alice  Bob  "])
        issue = _make_issue("Name", 0)
        fixer = TrimWhitespaceAutoFixer()
        new_table, changes = fixer.fix(table, [issue])
        assert new_table.columns[0].cells[0].value == "Alice Bob"

    def test_ignores_non_string_cells(self) -> None:
        table = _make_table("Age", [42, None, 3.14])
        issues = [_make_issue("Age", i) for i in range(3)]
        fixer = TrimWhitespaceAutoFixer()
        new_table, changes = fixer.fix(table, issues)
        assert new_table.columns[0].cells[0].value == 42
        assert new_table.columns[0].cells[1].value is None
        assert new_table.columns[0].cells[2].value == 3.14
        assert changes == []

    def test_only_fixes_rows_referenced_in_issues(self) -> None:
        table = _make_table("Name", ["  Alice  ", "  Bob  "])
        issue = _make_issue("Name", 0)  # only row 0
        fixer = TrimWhitespaceAutoFixer()
        new_table, changes = fixer.fix(table, [issue])
        assert new_table.columns[0].cells[0].value == "Alice"
        assert new_table.columns[0].cells[1].value == "  Bob  "  # unchanged

    def test_returns_change_with_before_and_after(self) -> None:
        table = _make_table("Name", [" Alice "])
        issue = _make_issue("Name", 0)
        fixer = TrimWhitespaceAutoFixer()
        _, changes = fixer.fix(table, [issue])
        assert len(changes) == 1
        assert changes[0].before == " Alice "
        assert changes[0].after == "Alice"
        assert changes[0].column_name == "Name"
        assert changes[0].row_index == 0

    def test_no_changes_when_already_clean(self) -> None:
        table = _make_table("Name", ["Alice"])
        issue = _make_issue("Name", 0)
        fixer = TrimWhitespaceAutoFixer()
        new_table, changes = fixer.fix(table, [issue])
        assert new_table.columns[0].cells[0].value == "Alice"
        assert changes == []

    def test_does_not_mutate_input_table(self) -> None:
        table = _make_table("Name", [" Alice "])
        issue = _make_issue("Name", 0)
        fixer = TrimWhitespaceAutoFixer()
        fixer.fix(table, [issue])
        assert table.columns[0].cells[0].value == " Alice "

    def test_skips_issues_not_of_whitespace_type(self) -> None:
        table = _make_table("Name", [" alice "])
        issue = _make_issue("Name", 0, itype=IssueType.INCONSISTENT_CAPITALIZATION)
        fixer = TrimWhitespaceAutoFixer()
        new_table, changes = fixer.fix(table, [issue])
        assert new_table.columns[0].cells[0].value == " alice "
        assert changes == []

    def test_multiple_columns_fixed_independently(self) -> None:
        cells_a = (Cell(CellPosition(0, 0), " Alice "),)
        cells_b = (Cell(CellPosition(0, 1), " Bob "),)
        col_a = Column(id=ColumnId("A"), cells=cells_a)
        col_b = Column(id=ColumnId("B"), cells=cells_b)
        table = Table(id=TableId("T_table_0"), columns=(col_a, col_b))
        issues = [
            _make_issue("A", 0),
            Issue(
                severity=IssueSeverity.WARNING,
                type=IssueType.EXTRA_WHITESPACE,
                table_id=TableId("T_table_0"),
                column_id=ColumnId("B"),
                row_index=0,
                message="whitespace issue",
            ),
        ]
        fixer = TrimWhitespaceAutoFixer()
        new_table, changes = fixer.fix(table, issues)
        assert new_table.columns[0].cells[0].value == "Alice"
        assert new_table.columns[1].cells[0].value == "Bob"
        assert len(changes) == 2

    def test_skips_issue_with_no_column_id(self) -> None:
        table = _make_table("Name", [" Alice "])
        issue = Issue(
            severity=IssueSeverity.WARNING,
            type=IssueType.EXTRA_WHITESPACE,
            table_id=TableId("T_table_0"),
            column_id=None,
            row_index=0,
            message="whitespace issue",
        )
        fixer = TrimWhitespaceAutoFixer()
        new_table, changes = fixer.fix(table, [issue])
        assert new_table.columns[0].cells[0].value == " Alice "
        assert changes == []
