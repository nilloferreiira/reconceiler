from __future__ import annotations

from typing import Any

from reconciler.core.domain.issues import Issue
from reconciler.core.domain.protocols import FixChange


class ReportGenerator:
    def to_markdown(self, issues: list[Issue], changes: list[FixChange]) -> str:
        lines: list[str] = ["# Reconciler Report", ""]

        lines.append(f"## Issues ({len(issues)} found)")
        lines.append("")
        if issues:
            lines.append("| Severity | Type | Table | Column | Row | Message |")
            lines.append("|---|---|---|---|---|---|")
            for issue in issues:
                col = issue.column_id.value if issue.column_id else "-"
                row = str(issue.row_index) if issue.row_index is not None else "-"
                lines.append(
                    f"| {issue.severity.name} | {issue.type.name} "
                    f"| {issue.table_id.value} | {col} | {row} | {issue.message} |"
                )
        else:
            lines.append("_No issues found._")
        lines.append("")

        lines.append(f"## Auto-fixes Applied ({len(changes)} changes)")
        lines.append("")
        if changes:
            lines.append("| Table | Column | Row | Before | After |")
            lines.append("|---|---|---|---|---|")
            for change in changes:
                lines.append(
                    f"| {change.table_id.value} | {change.column_name} "
                    f"| {change.row_index} | {change.before} | {change.after} |"
                )
        else:
            lines.append("_No changes applied._")
        lines.append("")

        return "\n".join(lines)

    def to_json(self, issues: list[Issue], changes: list[FixChange]) -> dict[str, Any]:
        return {
            "issues": [
                {
                    "severity": issue.severity.name,
                    "type": issue.type.name,
                    "table_id": issue.table_id.value,
                    "column_id": issue.column_id.value if issue.column_id else None,
                    "row_index": issue.row_index,
                    "message": issue.message,
                }
                for issue in issues
            ],
            "changes": [
                {
                    "table_id": change.table_id.value,
                    "column_name": change.column_name,
                    "row_index": change.row_index,
                    "before": change.before,
                    "after": change.after,
                }
                for change in changes
            ],
        }
