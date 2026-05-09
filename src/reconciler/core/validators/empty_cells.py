from __future__ import annotations

from reconciler.core.domain.entities import Table
from reconciler.core.domain.issues import Issue, IssueSeverity, IssueType


class EmptyCellsValidator:
    def validate(self, table: Table) -> list[Issue]:
        issues: list[Issue] = []
        for column in table.columns:
            for i, cell in enumerate(column.cells):
                if _is_empty(cell.value):
                    issues.append(
                        Issue(
                            severity=IssueSeverity.WARNING,
                            type=IssueType.EMPTY_CELL,
                            table_id=table.id,
                            column_id=column.id,
                            row_index=i,
                            message=f"Empty cell at column '{column.id.value}', row {i}.",
                        )
                    )
        return issues


def _is_empty(value: object) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    return False
