from __future__ import annotations

from pathlib import Path

from rich.console import Console

from reconciler.core.session.file_session_store import FileSessionStore

console = Console()


def clear() -> None:
    """Remove the current session data (.reconciler directory)."""
    store = FileSessionStore(base_path=Path.cwd())

    if not store.exists():
        console.print("[yellow]No active session to clear.[/yellow]")
        return

    store.clear()
    console.print("[green]✓[/green] Session cleared.")
