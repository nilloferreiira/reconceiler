from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId


@dataclass(frozen=True)
class Cell:
    position: CellPosition
    value: Any  # str | int | float | None


@dataclass(frozen=True)
class Column:
    id: ColumnId
    cells: tuple[Cell, ...]


@dataclass(frozen=True)
class Table:
    id: TableId
    columns: tuple[Column, ...]


@dataclass(frozen=True)
class Sheet:
    name: str
    raw_cells: tuple[Cell, ...]

    def __post_init__(self) -> None:
        if not self.name or not self.name.strip():
            raise ValueError("Sheet name cannot be empty")


@dataclass(frozen=True)
class Workbook:
    sheets: tuple[Sheet, ...]

    def __post_init__(self) -> None:
        if not self.sheets:
            raise ValueError("Workbook must have at least one sheets")
