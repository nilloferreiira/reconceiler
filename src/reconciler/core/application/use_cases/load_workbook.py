from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from reconciler.core.domain.entities import Workbook
from reconciler.core.domain.protocols import SessionStore, WorkbookReader


@dataclass(frozen=True)
class LoadResult:
    workbook: Workbook
    source_path: Path


class LoadWorkbookUseCase:
    def __init__(self, reader: WorkbookReader, session: SessionStore) -> None:
        self._reader = reader
        self._session = session

    def execute(self, path: Path) -> LoadResult:
        workbook = self._reader.read(path)
        self._session.save(workbook, [path])
        return LoadResult(workbook=workbook, source_path=path)
