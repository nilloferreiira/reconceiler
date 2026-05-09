from __future__ import annotations

import re

from reconciler.core.domain.entities import Table
from reconciler.core.domain.issues import Issue, IssueSeverity, IssueType

_DOUBLE_SPACE = re.compile(r"  +")


class TextInconsistenciesValidator:
    def validate(self, table: Table) -> list[Issue]:
        issues: list[Issue] = []
        for column in table.columns:
            string_values: list[tuple[int, str]] = [
                (i, cell.value)
                for i, cell in enumerate(column.cells)
                if isinstance(cell.value, str)
            ]

            # Detect whitespace issues
            for i, value in string_values:
                if value != value.strip() or _DOUBLE_SPACE.search(value):
                    issues.append(
                        Issue(
                            severity=IssueSeverity.WARNING,
                            type=IssueType.TEXT_INCONSISTENCY,
                            table_id=table.id,
                            column_id=column.id,
                            row_index=i,
                            message=(
                                f"Whitespace inconsistency in column "
                                f"'{column.id.value}', row {i}: {value!r}"
                            ),
                        )
                    )

            # Detect capitalization inconsistencies: same casefold but different form
            seen_canonical: dict[str, str] = {}
            cap_issue_rows: set[int] = set()
            for i, value in string_values:
                canonical = value.casefold()
                if canonical in seen_canonical:
                    if seen_canonical[canonical] != value:
                        cap_issue_rows.add(i)
                        # Find the first occurrence and flag it too
                        for j, v in string_values:
                            if v.casefold() == canonical and j not in cap_issue_rows:
                                cap_issue_rows.add(j)
                else:
                    seen_canonical[canonical] = value

            for idx in sorted(cap_issue_rows):
                issues.append(
                    Issue(
                        severity=IssueSeverity.WARNING,
                        type=IssueType.TEXT_INCONSISTENCY,
                        table_id=table.id,
                        column_id=column.id,
                        row_index=idx,
                        message=(
                            f"Capitalization inconsistency in column "
                            f"'{column.id.value}', row {idx}."
                        ),
                    )
                )

        return issues
