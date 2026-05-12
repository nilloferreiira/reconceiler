from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table as RichTable

from reconciler.core.application.use_cases.update import UpdateResult, UpdateUseCase
from reconciler.core.domain.exceptions import SessionNotFoundError, StaleSessionError
from reconciler.core.domain.update_specs import (
    AIUpdateSpec,
    LookupUpdateSpec,
    SetUpdateSpec,
    TemplateUpdateSpec,
)
from reconciler.core.domain.value_objects import TableId
from reconciler.core.excel.reader import ExcelReader
from reconciler.core.parsers.table_parser import ExcelTableParser
from reconciler.core.session.file_session_store import FileSessionStore
from reconciler.core.updater.dispatcher import UpdaterDispatcher

update_app = typer.Typer(
    name="update",
    help="Apply column updates to the loaded workbook.",
    no_args_is_help=True,
)

stdout_console = Console(highlight=False, markup=False)
stderr_console = Console(stderr=True, highlight=False)


def _display_result(result: UpdateResult) -> None:
    """Print a Rich table of changes, or a no-op message."""
    if not result.changes:
        stdout_console.print("No changes made.")
        return

    table = RichTable(show_header=True, header_style="bold")
    table.add_column("Row")
    table.add_column("Column")
    table.add_column("Before")
    table.add_column("After")

    for change in result.changes:
        table.add_row(
            str(change.row_index),
            change.column_name,
            str(change.before),
            str(change.after),
        )

    rich_console = Console()
    rich_console.print(table)


@update_app.command("set")
def set_cmd(
    table: str = typer.Option(..., "--table", help="Table ID to update."),
    column: str = typer.Option(..., "--column", help="Column name to update."),
    value: str = typer.Option(..., "--value", help="Value to set in all rows."),
) -> None:
    """Set all cells in a column to a fixed value."""
    session = FileSessionStore(base_path=Path.cwd())
    parser = ExcelTableParser()
    dispatcher = UpdaterDispatcher()
    spec = SetUpdateSpec(table_id=TableId(table), column=column, value=value)
    use_case = UpdateUseCase(session=session, parser=parser, dispatcher=dispatcher, spec=spec)

    try:
        result = use_case.execute()
    except (SessionNotFoundError, StaleSessionError) as exc:
        stderr_console.print(f"[bold red]Error:[/bold red] {exc}", highlight=False)
        raise typer.Exit(code=2) from exc
    except ValueError as exc:
        stderr_console.print(f"[bold red]Error:[/bold red] {exc}", highlight=False)
        raise typer.Exit(code=2) from exc

    _display_result(result)


@update_app.command("template")
def template_cmd(
    table: str = typer.Option(..., "--table", help="Table ID to update."),
    column: str = typer.Option(..., "--column", help="Column name to update."),
    template: str = typer.Option(
        ...,
        "--template",
        help="Python str.format_map template, e.g. '{first_name} {last_name}'.",
    ),
) -> None:
    """Compute column values using a Python str.format_map template."""
    session = FileSessionStore(base_path=Path.cwd())
    parser = ExcelTableParser()
    dispatcher = UpdaterDispatcher()
    spec = TemplateUpdateSpec(table_id=TableId(table), column=column, template=template)
    use_case = UpdateUseCase(session=session, parser=parser, dispatcher=dispatcher, spec=spec)

    try:
        result = use_case.execute()
    except (SessionNotFoundError, StaleSessionError) as exc:
        stderr_console.print(f"[bold red]Error:[/bold red] {exc}", highlight=False)
        raise typer.Exit(code=2) from exc
    except ValueError as exc:
        stderr_console.print(f"[bold red]Error:[/bold red] {exc}", highlight=False)
        raise typer.Exit(code=2) from exc

    _display_result(result)


@update_app.command("lookup")
def lookup_cmd(
    table: str = typer.Option(..., "--table", help="Table ID to update."),
    column: str = typer.Option(..., "--column", help="Column name to update."),
    lookup_file: Path = typer.Option(..., "--lookup-file", help="Path to the lookup XLSX file."),  # noqa: B008
    match_on: str = typer.Option(
        ..., "--match-on", help="Column in source table used as join key."
    ),
    take_value: str = typer.Option(
        ..., "--take-value", help="Column in lookup file to retrieve value from."
    ),
    template: str = typer.Option(
        "{lookup_value}",
        "--template",
        help="Template for the output value, e.g. '{lookup_value}'.",
    ),
) -> None:
    """Update a column via a keyed join against an external XLSX file."""
    session = FileSessionStore(base_path=Path.cwd())
    parser = ExcelTableParser()
    reader = ExcelReader()
    dispatcher = UpdaterDispatcher(reader=reader, parser=parser)
    spec = LookupUpdateSpec(
        table_id=TableId(table),
        column=column,
        lookup_file=lookup_file,
        match_on=match_on,
        take_value=take_value,
        template=template,
    )
    use_case = UpdateUseCase(session=session, parser=parser, dispatcher=dispatcher, spec=spec)

    try:
        result = use_case.execute()
    except (SessionNotFoundError, StaleSessionError) as exc:
        stderr_console.print(f"[bold red]Error:[/bold red] {exc}", highlight=False)
        raise typer.Exit(code=2) from exc
    except FileNotFoundError as exc:
        stderr_console.print(f"[bold red]Error:[/bold red] {exc}", highlight=False)
        raise typer.Exit(code=2) from exc
    except ValueError as exc:
        stderr_console.print(f"[bold red]Error:[/bold red] {exc}", highlight=False)
        raise typer.Exit(code=2) from exc

    _display_result(result)


@update_app.command("ai")
def ai_cmd(
    table: str = typer.Option(..., "--table", help="Table ID to update."),
    column: str = typer.Option(..., "--column", help="Column name to update."),
    prompt: str = typer.Option(
        ..., "--prompt", help="Instruction describing what to compute for each row."
    ),
) -> None:
    """Update a column using the Anthropic Claude AI (requires reconciler[ai])."""
    try:
        import anthropic  # noqa: F401
    except ImportError as exc:
        stderr_console.print(
            "[bold red]Error:[/bold red] The 'anthropic' package is not installed. "
            "Install it with: pip install reconciler\\[ai]",
            highlight=False,
        )
        raise typer.Exit(code=2) from exc

    session = FileSessionStore(base_path=Path.cwd())
    parser = ExcelTableParser()
    dispatcher = UpdaterDispatcher()
    spec = AIUpdateSpec(table_id=TableId(table), column=column, prompt=prompt)
    use_case = UpdateUseCase(session=session, parser=parser, dispatcher=dispatcher, spec=spec)

    try:
        result = use_case.execute()
    except (SessionNotFoundError, StaleSessionError) as exc:
        stderr_console.print(f"[bold red]Error:[/bold red] {exc}", highlight=False)
        raise typer.Exit(code=2) from exc
    except NotImplementedError as exc:
        stderr_console.print(f"[bold red]Error:[/bold red] {exc}", highlight=False)
        raise typer.Exit(code=2) from exc

    _display_result(result)
