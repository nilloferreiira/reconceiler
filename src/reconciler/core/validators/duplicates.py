from __future__ import annotations

from reconciler.core.domain.entities import Table
from reconciler.core.domain.issues import Issue, IssueSeverity, IssueType


class DuplicatesValidator:
    def __init__(self, *, case_insensitive: bool = False) -> None:
        self._case_insensitive = case_insensitive

    def validate(self, table: Table) -> list[Issue]:
        issues: list[Issue] = []
        for column in table.columns:
            seen: dict[object, int] = {}
            duplicate_indices: set[int] = set()

            for i, cell in enumerate(column.cells):
                if cell.value is None:
                    continue
                key = _normalize(cell.value, self._case_insensitive)
                if key in seen:
                    duplicate_indices.add(seen[key])
                    duplicate_indices.add(i)
                else:
                    seen[key] = i

            for idx in sorted(duplicate_indices):
                issues.append(
                    Issue(
                        severity=IssueSeverity.WARNING,
                        type=IssueType.DUPLICATE,
                        table_id=table.id,
                        column_id=column.id,
                        row_index=idx,
                        message=(f"Duplicate value in column '{column.id.value}', row {idx}."),
                    )
                )
        return issues


def _normalize(value: object, case_insensitive: bool) -> object:
    if case_insensitive and isinstance(value, str):
        return value.casefold()
    return value
