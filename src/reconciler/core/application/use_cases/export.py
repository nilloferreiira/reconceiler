from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from reconciler.core.domain.protocols import SessionStore, WorkbookWriter


@dataclass(frozen=True)
class ExportResult:
    output_path: Path


class ExportUseCase:
    def __init__(self, session: SessionStore, writer: WorkbookWriter) -> None:
        self._session = session
        self._writer = writer

    def execute(self, output_path: Path, *, overwrite: bool = False) -> ExportResult:
        self._session.check_stale()
        workbook = self._session.load()
        self._writer.write(workbook, output_path, overwrite=overwrite)
        return ExportResult(output_path=output_path)
