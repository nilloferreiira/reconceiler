from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from reconciler.core.domain.value_objects import TableId


@dataclass(frozen=True)
class SetUpdateSpec:
    """Set all cells in a column to a fixed value."""

    table_id: TableId
    column: str
    value: Any


@dataclass(frozen=True)
class TemplateUpdateSpec:
    """Compute column values using a Python str.format_map template.

    The template receives other column values as context, e.g.
    ``"{first_name} {last_name}"`` builds a full-name column.
    """

    table_id: TableId
    column: str
    template: str


@dataclass(frozen=True)
class LookupUpdateSpec:
    """Keyed join against an external XLSX file.

    For each row, the value of ``match_on`` is used to look up the matching
    row in ``lookup_file``, and the value from ``take_value`` column is
    substituted into ``template``.
    """

    table_id: TableId
    column: str
    lookup_file: Path
    match_on: str
    take_value: str
    template: str = field(default="{lookup_value}")


@dataclass(frozen=True)
class AIUpdateSpec:
    """Send column values to Claude via the Anthropic SDK.

    The ``prompt`` is a user-supplied instruction describing what to compute.
    """

    table_id: TableId
    column: str
    prompt: str


UpdateSpec = SetUpdateSpec | TemplateUpdateSpec | LookupUpdateSpec | AIUpdateSpec
