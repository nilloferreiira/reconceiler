from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

from reconciler.core.domain.entities import Sheet, Table, Workbook
from reconciler.core.domain.issues import Issue
from reconciler.core.domain.update_specs import UpdateSpec
from reconciler.core.domain.value_objects import FileHash, TableId


@dataclass(frozen=True)
class FixChange:
    table_id: TableId
    row_index: int
    column_name: str
    before: Any
    after: Any


@runtime_checkable
class WorkbookReader(Protocol):
    def read(self, path: Path) -> Workbook: ...


@runtime_checkable
class WorkbookWriter(Protocol):
    def write(self, workbook: Workbook, path: Path, *, overwrite: bool = False) -> None: ...


@runtime_checkable
class SessionStore(Protocol):
    def save(self, workbook: Workbook, source_paths: list[Path]) -> None: ...

    def load(self) -> Workbook: ...

    def clear(self) -> None: ...

    def exists(self) -> bool: ...

    def is_stale(self, current_hashes: dict[Path, FileHash]) -> bool: ...

    def check_stale(self) -> None: ...

    def get_source_paths(self) -> list[Path]: ...

    def get_metadata(self) -> dict[str, Any]: ...


@runtime_checkable
class TableParser(Protocol):
    def parse(self, sheet: Sheet) -> list[Table]: ...


@runtime_checkable
class Validator(Protocol):
    def validate(self, table: Table) -> list[Issue]: ...


@runtime_checkable
class AutoFixer(Protocol):
    def fix(self, table: Table, issues: list[Issue]) -> tuple[Table, list[FixChange]]: ...


@runtime_checkable
class Updater(Protocol):
    def apply(self, table: Table, spec: UpdateSpec) -> tuple[Table, list[FixChange]]: ...


@runtime_checkable
class UpdateDispatcher(Protocol):
    def dispatch(self, table: Table, spec: UpdateSpec) -> tuple[Table, list[FixChange]]: ...
