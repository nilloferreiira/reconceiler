from __future__ import annotations

from reconciler.core.domain.entities import Table
from reconciler.core.domain.issues import Issue, IssueSeverity, IssueType
from reconciler.core.matching.similarity import find_similar


class SimilarityValidator:
    def __init__(self, threshold: float = 85) -> None:
        self._threshold = threshold

    def validate(self, table: Table) -> list[Issue]:
        issues: list[Issue] = []
        for column in table.columns:
            string_cells = [
                (i, cell.value)
                for i, cell in enumerate(column.cells)
                if isinstance(cell.value, str)
            ]
            if len(string_cells) < 2:
                continue

            values = [v for _, v in string_cells]
            groups = find_similar(values, threshold=self._threshold)

            for group in groups:
                for value in group:
                    for idx, v in string_cells:
                        if v == value:
                            issues.append(
                                Issue(
                                    severity=IssueSeverity.WARNING,
                                    type=IssueType.SIMILARITY,
                                    table_id=table.id,
                                    column_id=column.id,
                                    row_index=idx,
                                    message=(
                                        f"Similar values detected in column "
                                        f"'{column.id.value}', row {idx}: {value!r}"
                                    ),
                                )
                            )
                            break

        return issues
