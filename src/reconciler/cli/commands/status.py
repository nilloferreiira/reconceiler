from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table as RichTable

from reconciler.core.session.file_session_store import FileSessionStore
from reconciler.core.session.hashing import compute_file_hash

console = Console()


def status() -> None:
    """Show the current session state."""
    store = FileSessionStore(base_path=Path.cwd())

    if not store.exists():
        console.print(
            "[bold red]No active session.[/bold red] Run [bold]reconciler load <file>[/bold] first."
        )
        raise typer.Exit(code=2)

    session_file = Path.cwd() / ".reconciler" / "session.json"
    session = json.loads(session_file.read_text(encoding="utf-8"))

    source_paths = [Path(p) for p in session.get("source_paths", [])]
    saved_hashes: dict[str, str] = session.get("source_hashes", {})

    is_stale = False
    rows = []
    for path in source_paths:
        if not path.exists():
            freshness = "[red]missing[/red]"
            is_stale = True
        else:
            current_hash = compute_file_hash(path).value
            saved_hash = saved_hashes.get(str(path))
            if saved_hash and current_hash == saved_hash:
                freshness = "[green]fresh[/green]"
            else:
                freshness = "[yellow]stale[/yellow]"
                is_stale = True
        rows.append((path.name, str(path), freshness))

    table = RichTable(title="Session Status")
    table.add_column("File")
    table.add_column("Path")
    table.add_column("State")
    for name, path_str, freshness in rows:
        table.add_row(name, path_str, freshness)

    console.print(table)
    console.print(f"Created: {session.get('created_at', 'unknown')}")

    if is_stale:
        console.print(
            "[yellow]Session is stale. Run [bold]reconciler load <file>[/bold] to refresh.[/yellow]"
        )
