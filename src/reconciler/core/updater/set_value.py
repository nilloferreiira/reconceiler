from __future__ import annotations

from reconciler.core.domain.entities import Cell, Column, Table
from reconciler.core.domain.protocols import FixChange
from reconciler.core.domain.update_specs import UpdateSpec


class SetValueUpdater:
    """Set every cell in a column to a fixed value.

    Implements the ``Updater`` protocol from ``core/domain/protocols.py``.
    Never mutates the input ``Table`` — returns a new immutable ``Table``.
    """

    def apply(self, table: Table, spec: UpdateSpec) -> tuple[Table, list[FixChange]]:
        from reconciler.core.domain.update_specs import SetUpdateSpec

        if not isinstance(spec, SetUpdateSpec):
            raise TypeError(f"SetValueUpdater requires SetUpdateSpec, got {type(spec)}")

        col_names = {col.id.value for col in table.columns}
        if spec.column not in col_names:
            raise ValueError(
                f"Column '{spec.column}' not found in table '{table.id.value}'. "
                f"Available columns: {sorted(col_names)}"
            )

        changes: list[FixChange] = []
        new_columns: list[Column] = []

        for col in table.columns:
            if col.id.value != spec.column:
                new_columns.append(col)
                continue

            new_cells: list[Cell] = []
            for cell in col.cells:
                if cell.value == spec.value:
                    new_cells.append(cell)
                else:
                    changes.append(
                        FixChange(
                            table_id=table.id,
                            row_index=cell.position.row,
                            column_name=col.id.value,
                            before=cell.value,
                            after=spec.value,
                        )
                    )
                    new_cells.append(Cell(position=cell.position, value=spec.value))
            new_columns.append(Column(id=col.id, cells=tuple(new_cells)))

        return Table(id=table.id, columns=tuple(new_columns)), changes
