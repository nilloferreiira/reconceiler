from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from reconciler.core.domain.value_objects import TableId


@dataclass(frozen=True)
class ColumnInfo:
    """Metadata about a single column in a table.

    ``sample_values`` contains up to 5 non-None representative values.
    """

    name: str
    sample_values: tuple[Any, ...]
    row_count: int


@dataclass(frozen=True)
class TableInfo:
    """Metadata about a parsed table, including its columns."""

    table_id: TableId
    columns: tuple[ColumnInfo, ...]


@dataclass(frozen=True)
class SessionInfo:
    """Metadata about the loaded session (source files and timestamp)."""

    source_paths: tuple[str, ...]
    created_at: str


@dataclass(frozen=True)
class DescribeResult:
    """Top-level result returned by the describe use case.

    ``status`` is ``"fresh"`` when session hashes match the source files,
    or ``"stale"`` when at least one file has changed since load.
    """

    tables: tuple[TableInfo, ...]
    session: SessionInfo
    status: Literal["fresh", "stale"]
