from __future__ import annotations

import typer

from reconciler.cli.commands.autofix import autofix
from reconciler.cli.commands.clear import clear
from reconciler.cli.commands.describe import describe
from reconciler.cli.commands.export import export
from reconciler.cli.commands.load import load
from reconciler.cli.commands.status import status
from reconciler.cli.commands.update import update_app
from reconciler.cli.commands.validate import validate

app = typer.Typer(name="reconciler", no_args_is_help=True)


@app.callback()
def _root() -> None:
    """Reconcile, validate, and correct data in XLSX spreadsheets."""


app.command("load")(load)
app.command("validate")(validate)
app.command("autofix")(autofix)
app.command("export")(export)
app.command("status")(status)
app.command("clear")(clear)
app.command("describe")(describe)
app.add_typer(update_app, name="update")
