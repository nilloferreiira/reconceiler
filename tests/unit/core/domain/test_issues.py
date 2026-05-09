import pytest

from reconciler.core.domain.issues import Issue, IssueSeverity, IssueType
from reconciler.core.domain.value_objects import ColumnId, TableId


class TestIssueSeverity:
    def test_has_expected_values(self) -> None:
        assert IssueSeverity.ERROR
        assert IssueSeverity.WARNING
        assert IssueSeverity.INFO

    def test_ordering_error_gt_warning(self) -> None:
        assert IssueSeverity.ERROR > IssueSeverity.WARNING

    def test_ordering_warning_gt_info(self) -> None:
        assert IssueSeverity.WARNING > IssueSeverity.INFO


class TestIssueType:
    def test_has_expected_values(self) -> None:
        assert IssueType.EMPTY_CELL
        assert IssueType.DUPLICATE
        assert IssueType.TEXT_INCONSISTENCY
        assert IssueType.SIMILARITY


class TestIssue:
    def _make_issue(self, **overrides: object) -> Issue:
        defaults: dict[str, object] = {
            "severity": IssueSeverity.ERROR,
            "type": IssueType.EMPTY_CELL,
            "table_id": TableId("t1"),
            "message": "Cell is empty",
            "column_id": None,
            "row_index": None,
        }
        defaults.update(overrides)
        return Issue(**defaults)  # type: ignore[arg-type]

    def test_construction_minimal(self) -> None:
        issue = self._make_issue()
        assert issue.severity == IssueSeverity.ERROR
        assert issue.type == IssueType.EMPTY_CELL
        assert issue.table_id == TableId("t1")
        assert issue.message == "Cell is empty"
        assert issue.column_id is None
        assert issue.row_index is None

    def test_construction_with_optional_fields(self) -> None:
        issue = self._make_issue(column_id=ColumnId("name"), row_index=5)
        assert issue.column_id == ColumnId("name")
        assert issue.row_index == 5

    def test_equality(self) -> None:
        assert self._make_issue() == self._make_issue()

    def test_hashable(self) -> None:
        issue = self._make_issue()
        assert len({issue, issue}) == 1

    def test_immutable(self) -> None:
        issue = self._make_issue()
        with pytest.raises((AttributeError, TypeError)):
            issue.message = "other"  # type: ignore[misc]

    def test_empty_message_raises(self) -> None:
        with pytest.raises(ValueError, match="message"):
            self._make_issue(message="")
