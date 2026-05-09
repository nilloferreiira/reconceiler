from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table as RichTable

from reconciler.core.application.use_cases.load_workbook import LoadWorkbookUseCase
from reconciler.core.excel.reader import ExcelReader
from reconciler.core.session.file_session_store import FileSessionStore

console = Console()


def load(
    path_str: str = typer.Argument(..., metavar="PATH", help="Path to the XLSX file to load."),
) -> None:
    """Load an XLSX file and save it to the local session."""
    path = Path(path_str)
    reader = ExcelReader()
    session = FileSessionStore(base_path=Path.cwd())
    use_case = LoadWorkbookUseCase(reader=reader, session=session)

    try:
        result = use_case.execute(path)
    except FileNotFoundError as exc:
        console.print(f"[bold red]Error:[/bold red] {exc}")
        raise typer.Exit(code=2) from exc

    table = RichTable(title=f"Loaded: {path.name}")
    table.add_column("Sheet", style="cyan")
    table.add_column("Cells", justify="right")
    for sheet in result.workbook.sheets:
        table.add_row(sheet.name, str(len(sheet.raw_cells)))
    console.print(table)
    n = len(result.workbook.sheets)
    console.print(f"[green]✓[/green] {n} sheet(s) loaded from [bold]{path.name}[/bold]")
