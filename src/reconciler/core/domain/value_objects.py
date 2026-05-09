from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TableId:
    value: str

    def __post_init__(self) -> None:
        if not self.value or not self.value.strip():
            raise ValueError("TableId cannot be empty")


@dataclass(frozen=True)
class ColumnId:
    value: str

    def __post_init__(self) -> None:
        if not self.value or not self.value.strip():
            raise ValueError("ColumnId cannot be empty")


@dataclass(frozen=True)
class CellPosition:
    row: int
    col: int

    def __post_init__(self) -> None:
        if self.row < 0:
            raise ValueError("CellPosition row cannot be negative")
        if self.col < 0:
            raise ValueError("CellPosition col cannot be negative")


@dataclass(frozen=True)
class FileHash:
    value: str

    def __post_init__(self) -> None:
        if not self.value or not self.value.strip():
            raise ValueError("FileHash cannot be empty")
