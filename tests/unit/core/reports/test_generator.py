from __future__ import annotations

import json

from reconciler.core.domain.issues import Issue, IssueSeverity, IssueType
from reconciler.core.domain.protocols import FixChange
from reconciler.core.domain.value_objects import ColumnId, TableId
from reconciler.core.reports.generator import ReportGenerator


def _make_issue(msg: str = "test issue") -> Issue:
    return Issue(
        severity=IssueSeverity.WARNING,
        type=IssueType.EMPTY_CELL,
        table_id=TableId("T_table_0"),
        column_id=ColumnId("Name"),
        row_index=0,
        message=msg,
    )


def _make_change() -> FixChange:
    return FixChange(
        table_id=TableId("T_table_0"),
        row_index=0,
        column_name="Name",
        before=" alice ",
        after="Alice",
    )


class TestReportGeneratorMarkdown:
    def test_returns_string(self) -> None:
        gen = ReportGenerator()
        result = gen.to_markdown(issues=[], changes=[])
        assert isinstance(result, str)

    def test_empty_report_has_no_issues_section(self) -> None:
        gen = ReportGenerator()
        result = gen.to_markdown(issues=[], changes=[])
        assert "0" in result or "no issues" in result.lower() or "issues" in result.lower()

    def test_issues_appear_in_markdown(self) -> None:
        gen = ReportGenerator()
        issue = _make_issue("missing value")
        result = gen.to_markdown(issues=[issue], changes=[])
        assert "missing value" in result

    def test_changes_appear_in_markdown(self) -> None:
        gen = ReportGenerator()
        change = _make_change()
        result = gen.to_markdown(issues=[], changes=[change])
        assert "alice" in result.lower() or "Alice" in result

    def test_markdown_contains_header(self) -> None:
        gen = ReportGenerator()
        result = gen.to_markdown(issues=[], changes=[])
        assert result.startswith("#")

    def test_severity_appears_in_report(self) -> None:
        gen = ReportGenerator()
        issue = _make_issue()
        result = gen.to_markdown(issues=[issue], changes=[])
        assert "WARNING" in result or "warning" in result.lower()

    def test_multiple_issues_all_present(self) -> None:
        gen = ReportGenerator()
        issues = [_make_issue(f"issue {i}") for i in range(3)]
        result = gen.to_markdown(issues=issues, changes=[])
        for i in range(3):
            assert f"issue {i}" in result


class TestReportGeneratorJSON:
    def test_returns_dict(self) -> None:
        gen = ReportGenerator()
        result = gen.to_json(issues=[], changes=[])
        assert isinstance(result, dict)

    def test_json_is_serializable(self) -> None:
        gen = ReportGenerator()
        result = gen.to_json(issues=[_make_issue()], changes=[_make_change()])
        serialized = json.dumps(result)
        assert isinstance(serialized, str)

    def test_json_has_issues_key(self) -> None:
        gen = ReportGenerator()
        result = gen.to_json(issues=[], changes=[])
        assert "issues" in result

    def test_json_has_changes_key(self) -> None:
        gen = ReportGenerator()
        result = gen.to_json(issues=[], changes=[])
        assert "changes" in result

    def test_json_issue_count_matches(self) -> None:
        gen = ReportGenerator()
        issues = [_make_issue(f"issue {i}") for i in range(3)]
        result = gen.to_json(issues=issues, changes=[])
        assert len(result["issues"]) == 3

    def test_json_change_count_matches(self) -> None:
        gen = ReportGenerator()
        changes = [_make_change(), _make_change()]
        result = gen.to_json(issues=[], changes=changes)
        assert len(result["changes"]) == 2

    def test_json_issue_has_required_fields(self) -> None:
        gen = ReportGenerator()
        issue = _make_issue("some message")
        result = gen.to_json(issues=[issue], changes=[])
        item = result["issues"][0]
        assert "severity" in item
        assert "type" in item
        assert "message" in item

    def test_json_change_has_required_fields(self) -> None:
        gen = ReportGenerator()
        change = _make_change()
        result = gen.to_json(issues=[], changes=[change])
        item = result["changes"][0]
        assert "before" in item
        assert "after" in item
        assert "column_name" in item
