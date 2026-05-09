from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table as RichTable

from reconciler.core.application.use_cases.validate import ValidateUseCase
from reconciler.core.parsers.table_parser import ExcelTableParser
from reconciler.core.session.exceptions import SessionNotFoundError, StaleSessionError
from reconciler.core.session.file_session_store import FileSessionStore
from reconciler.core.validators.duplicates import DuplicatesValidator
from reconciler.core.validators.empty_cells import EmptyCellsValidator
from reconciler.core.validators.similarity import SimilarityValidator
from reconciler.core.validators.text_inconsistencies import TextInconsistenciesValidator

console = Console()


def validate() -> None:
    """Run all validators on the loaded session and report issues."""
    session = FileSessionStore(base_path=Path.cwd())
    parser = ExcelTableParser()
    validators = [
        EmptyCellsValidator(),
        DuplicatesValidator(),
        TextInconsistenciesValidator(),
        SimilarityValidator(),
    ]
    use_case = ValidateUseCase(session=session, parser=parser, validators=validators)

    try:
        result = use_case.execute()
    except SessionNotFoundError as exc:
        console.print(f"[bold red]Error:[/bold red] {exc}")
        raise typer.Exit(code=2) from exc
    except StaleSessionError as exc:
        console.print(f"[bold yellow]Warning:[/bold yellow] {exc}")
        raise typer.Exit(code=2) from exc

    if not result.issues:
        console.print("[green]✓[/green] No issues found.")
        return

    table = RichTable(title=f"Issues found: {len(result.issues)}")
    table.add_column("Severity", style="yellow")
    table.add_column("Type")
    table.add_column("Table")
    table.add_column("Column")
    table.add_column("Row", justify="right")
    table.add_column("Message")

    for issue in sorted(result.issues, key=lambda i: (-i.severity, str(i.table_id.value))):
        table.add_row(
            issue.severity.name,
            issue.type.name,
            issue.table_id.value,
            issue.column_id.value if issue.column_id else "-",
            str(issue.row_index) if issue.row_index is not None else "-",
            issue.message,
        )
    console.print(table)
