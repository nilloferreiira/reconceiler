from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console

from reconciler.core.application.use_cases.describe import DescribeUseCase
from reconciler.core.domain.exceptions import SessionNotFoundError
from reconciler.core.parsers.table_parser import ExcelTableParser
from reconciler.core.session.file_session_store import FileSessionStore

stdout_console = Console(highlight=False, markup=False)
stderr_console = Console(stderr=True)


def describe() -> None:
    """Describe the structure of the loaded workbook as JSON."""
    session = FileSessionStore(base_path=Path.cwd())
    parser = ExcelTableParser()
    use_case = DescribeUseCase(session=session, parser=parser)

    try:
        result = use_case.execute()
    except SessionNotFoundError as exc:
        stderr_console.print(f"[bold red]Error:[/bold red] {exc}", highlight=False)
        raise typer.Exit(code=2) from exc

    output = {
        "status": result.status,
        "session": {
            "source_paths": list(result.session.source_paths),
            "created_at": result.session.created_at,
        },
        "tables": [
            {
                "table_id": table.table_id.value,
                "columns": [
                    {
                        "name": col.name,
                        "row_count": col.row_count,
                        "sample_values": list(col.sample_values),
                    }
                    for col in table.columns
                ],
            }
            for table in result.tables
        ],
    }
    stdout_console.print(json.dumps(output, indent=2, default=str))
