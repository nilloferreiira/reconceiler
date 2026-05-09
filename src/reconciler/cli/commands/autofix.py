from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table as RichTable

from reconciler.core.application.use_cases.autofix import AutoFixUseCase
from reconciler.core.autofix.normalize_case import NormalizeCaseAutoFixer
from reconciler.core.autofix.trim_whitespace import TrimWhitespaceAutoFixer
from reconciler.core.parsers.table_parser import ExcelTableParser
from reconciler.core.session.exceptions import SessionNotFoundError, StaleSessionError
from reconciler.core.session.file_session_store import FileSessionStore
from reconciler.core.validators.duplicates import DuplicatesValidator
from reconciler.core.validators.empty_cells import EmptyCellsValidator
from reconciler.core.validators.similarity import SimilarityValidator
from reconciler.core.validators.text_inconsistencies import TextInconsistenciesValidator

console = Console()


def autofix() -> None:
    """Apply automatic fixes to the loaded session and save the result."""
    session = FileSessionStore(base_path=Path.cwd())
    parser = ExcelTableParser()
    validators = [
        EmptyCellsValidator(),
        DuplicatesValidator(),
        TextInconsistenciesValidator(),
        SimilarityValidator(),
    ]
    fixers = [
        TrimWhitespaceAutoFixer(),
        NormalizeCaseAutoFixer(),
    ]
    use_case = AutoFixUseCase(session=session, parser=parser, validators=validators, fixers=fixers)

    try:
        result = use_case.execute()
    except SessionNotFoundError as exc:
        console.print(f"[bold red]Error:[/bold red] {exc}")
        raise typer.Exit(code=2) from exc
    except StaleSessionError as exc:
        console.print(f"[bold yellow]Warning:[/bold yellow] {exc}")
        raise typer.Exit(code=2) from exc

    if not result.changes:
        console.print("[green]✓[/green] No changes applied.")
        return

    table = RichTable(title=f"Changes applied: {len(result.changes)}")
    table.add_column("Table")
    table.add_column("Column")
    table.add_column("Row", justify="right")
    table.add_column("Before")
    table.add_column("After")

    for change in result.changes:
        table.add_row(
            change.table_id.value,
            change.column_name,
            str(change.row_index),
            str(change.before),
            str(change.after),
        )
    console.print(table)
