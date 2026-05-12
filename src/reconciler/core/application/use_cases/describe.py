from __future__ import annotations

from typing import Literal

from reconciler.core.domain.describe_types import (
    ColumnInfo,
    DescribeResult,
    SessionInfo,
    TableInfo,
)
from reconciler.core.domain.protocols import SessionStore, TableParser
from reconciler.core.session.exceptions import SessionNotFoundError, StaleSessionError

_SAMPLE_CAP = 5


class DescribeUseCase:
    """Return a structured description of all tables in the loaded session."""

    def __init__(self, session: SessionStore, parser: TableParser) -> None:
        self._session = session
        self._parser = parser

    def execute(self) -> DescribeResult:
        metadata = self._session.get_metadata()

        status: Literal["fresh", "stale"]
        try:
            self._session.check_stale()
            status = "fresh"
        except StaleSessionError:
            status = "stale"
        except SessionNotFoundError:
            raise

        workbook = self._session.load()

        table_infos: list[TableInfo] = []
        for sheet in workbook.sheets:
            tables = self._parser.parse(sheet)
            for table in tables:
                column_infos = tuple(
                    ColumnInfo(
                        name=col.id.value,
                        row_count=len(col.cells),
                        sample_values=tuple(
                            cell.value
                            for cell in col.cells
                            if cell.value is not None
                        )[:_SAMPLE_CAP],
                    )
                    for col in table.columns
                )
                table_infos.append(
                    TableInfo(table_id=table.id, columns=column_infos)
                )

        source_paths: tuple[str, ...] = tuple(metadata.get("source_paths", []))
        created_at: str = metadata.get("created_at", "")

        session_info = SessionInfo(
            source_paths=source_paths,
            created_at=created_at,
        )

        return DescribeResult(
            tables=tuple(table_infos),
            session=session_info,
            status=status,
        )
