from __future__ import annotations

from typing import Any

from reconciler.core.domain.entities import Cell, Column, Table
from reconciler.core.domain.protocols import FixChange
from reconciler.core.domain.update_specs import UpdateSpec

_SENTINEL = object()


class _SafeFormatMap(dict):  # type: ignore[type-arg]
    """A dict subclass that returns a sentinel for missing keys.

    When a template key is absent from the row context, ``format_map``
    raises ``KeyError`` by default.  This subclass intercepts missing keys
    and records them so callers can detect incomplete substitutions without
    raising an exception.
    """

    def __init__(self, data: dict[str, Any]) -> None:
        super().__init__(data)
        self._missing: list[str] = []

    def __missing__(self, key: str) -> Any:
        self._missing.append(key)
        return f"{{{key}}}"  # leave the placeholder as-is

    @property
    def has_missing(self) -> bool:
        return bool(self._missing)


class TemplateUpdater:
    """Compute column values using a Python str.format_map template.

    For each row, builds a context dict mapping every column name to its
    cell value, then applies the template. If any key referenced in the
    template is absent from the context (i.e. the column does not exist in
    the table), the cell is left unchanged and no ``FixChange`` is emitted.

    Implements the ``Updater`` protocol from ``core/domain/protocols.py``.
    Never mutates the input ``Table`` — returns a new immutable ``Table``.
    """

    def apply(self, table: Table, spec: UpdateSpec) -> tuple[Table, list[FixChange]]:
        from reconciler.core.domain.update_specs import TemplateUpdateSpec

        if not isinstance(spec, TemplateUpdateSpec):
            raise TypeError(
                f"TemplateUpdater requires TemplateUpdateSpec, got {type(spec)}"
            )

        col_names = {col.id.value for col in table.columns}
        if spec.column not in col_names:
            raise ValueError(
                f"Column '{spec.column}' not found in table '{table.id.value}'. "
                f"Available columns: {sorted(col_names)}"
            )

        # Build row-oriented lookup: row_index → {col_name: value}
        num_rows = max(
            (len(col.cells) for col in table.columns), default=0
        )
        row_contexts: list[dict[str, Any]] = [{} for _ in range(num_rows)]
        for col in table.columns:
            for cell in col.cells:
                row_contexts[cell.position.row][col.id.value] = cell.value

        changes: list[FixChange] = []
        new_columns: list[Column] = []

        for col in table.columns:
            if col.id.value != spec.column:
                new_columns.append(col)
                continue

            new_cells: list[Cell] = []
            for cell in col.cells:
                ctx = _SafeFormatMap(row_contexts[cell.position.row])
                computed = spec.template.format_map(ctx)

                if ctx.has_missing:
                    # Template references absent column → leave cell unchanged
                    new_cells.append(cell)
                    continue

                if computed == cell.value:
                    new_cells.append(cell)
                else:
                    changes.append(
                        FixChange(
                            table_id=table.id,
                            row_index=cell.position.row,
                            column_name=col.id.value,
                            before=cell.value,
                            after=computed,
                        )
                    )
                    new_cells.append(Cell(position=cell.position, value=computed))

            new_columns.append(Column(id=col.id, cells=tuple(new_cells)))

        return Table(id=table.id, columns=tuple(new_columns)), changes
