from __future__ import annotations

from enum import Enum, auto

from reconciler.core.domain.entities import Cell, Column, Table
from reconciler.core.domain.issues import Issue, IssueType
from reconciler.core.domain.protocols import FixChange


class CaseMode(Enum):
    TITLE = auto()
    LOWER = auto()
    UPPER = auto()


def _apply_mode(value: str, mode: CaseMode) -> str:
    if mode == CaseMode.TITLE:
        return value.title()
    if mode == CaseMode.LOWER:
        return value.lower()
    return value.upper()


class NormalizeCaseAutoFixer:
    def __init__(self, mode: CaseMode = CaseMode.TITLE) -> None:
        self._mode = mode

    def fix(self, table: Table, issues: list[Issue]) -> tuple[Table, list[FixChange]]:
        cap_issues: dict[str, set[int]] = {}
        for issue in issues:
            if issue.type != IssueType.INCONSISTENT_CAPITALIZATION:
                continue
            if issue.column_id is None or issue.row_index is None:
                continue
            cap_issues.setdefault(issue.column_id.value, set()).add(issue.row_index)

        changes: list[FixChange] = []
        new_columns: list[Column] = []

        for col in table.columns:
            affected_rows = cap_issues.get(col.id.value, set())
            if not affected_rows:
                new_columns.append(col)
                continue

            new_cells: list[Cell] = []
            for cell in col.cells:
                if cell.position.row in affected_rows and isinstance(cell.value, str):
                    fixed = _apply_mode(cell.value, self._mode)
                    if fixed != cell.value:
                        changes.append(
                            FixChange(
                                table_id=table.id,
                                row_index=cell.position.row,
                                column_name=col.id.value,
                                before=cell.value,
                                after=fixed,
                            )
                        )
                        new_cells.append(Cell(position=cell.position, value=fixed))
                    else:
                        new_cells.append(cell)
                else:
                    new_cells.append(cell)
            new_columns.append(Column(id=col.id, cells=tuple(new_cells)))

        return Table(id=table.id, columns=tuple(new_columns)), changes
