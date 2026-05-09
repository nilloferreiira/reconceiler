from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from reconciler.core.application.use_cases.export import ExportUseCase
from reconciler.core.excel.writer import ExcelWriter
from reconciler.core.session.exceptions import SessionNotFoundError, StaleSessionError
from reconciler.core.session.file_session_store import FileSessionStore

console = Console()


def export(
    path_str: str = typer.Argument(..., metavar="PATH", help="Destination path for the XLSX file."),
    force: bool = typer.Option(False, "--force", help="Overwrite existing file."),
) -> None:
    """Export the current session workbook to an XLSX file."""
    output_path = Path(path_str)
    session = FileSessionStore(base_path=Path.cwd())
    writer = ExcelWriter()
    use_case = ExportUseCase(session=session, writer=writer)

    try:
        result = use_case.execute(output_path, overwrite=force)
    except SessionNotFoundError as exc:
        console.print(f"[bold red]Error:[/bold red] {exc}")
        raise typer.Exit(code=2) from exc
    except StaleSessionError as exc:
        console.print(f"[bold yellow]Warning:[/bold yellow] {exc}")
        raise typer.Exit(code=2) from exc
    except FileExistsError as exc:
        console.print(f"[bold red]Error:[/bold red] {exc}")
        console.print("Use [bold]--force[/bold] to overwrite.")
        raise typer.Exit(code=2) from exc

    console.print(f"[green]✓[/green] Exported to [bold]{result.output_path}[/bold]")
