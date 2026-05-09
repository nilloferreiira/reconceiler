from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum, auto

from reconciler.core.domain.value_objects import ColumnId, TableId


class IssueSeverity(IntEnum):
    INFO = auto()
    WARNING = auto()
    ERROR = auto()


class IssueType(IntEnum):
    EMPTY_CELL = auto()
    DUPLICATE = auto()
    TEXT_INCONSISTENCY = auto()
    SIMILARITY = auto()
    EXTRA_WHITESPACE = auto()
    INCONSISTENT_CAPITALIZATION = auto()


@dataclass(frozen=True)
class Issue:
    severity: IssueSeverity
    type: IssueType
    table_id: TableId
    message: str
    column_id: ColumnId | None = None
    row_index: int | None = None

    def __post_init__(self) -> None:
        if not self.message:
            raise ValueError("Issue message cannot be empty")
