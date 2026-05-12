from __future__ import annotations

from typing import Any

from reconciler.core.domain.entities import Cell, Column, Table
from reconciler.core.domain.protocols import FixChange, TableParser, WorkbookReader
from reconciler.core.domain.update_specs import UpdateSpec


class LookupUpdater:
    """Keyed join against an external XLSX file.

    For each row in the source table, the value of ``spec.match_on`` is used
    to look up the matching row in the external XLSX (loaded via the injected
    ``reader`` and parsed via ``parser``).  When a match is found, the value
    from ``spec.take_value`` is substituted into ``spec.template`` and written
    to ``spec.column``.  Rows without a matching key are left unchanged and
    produce no ``FixChange``.

    Implements the ``Updater`` protocol from ``core/domain/protocols.py``.
    Never mutates the input ``Table`` — returns a new immutable ``Table``.
    """

    def __init__(self, reader: WorkbookReader, parser: TableParser) -> None:
        self._reader = reader
        self._parser = parser

    def apply(self, table: Table, spec: UpdateSpec) -> tuple[Table, list[FixChange]]:
        from reconciler.core.domain.update_specs import LookupUpdateSpec

        if not isinstance(spec, LookupUpdateSpec):
            raise TypeError(f"LookupUpdater requires LookupUpdateSpec, got {type(spec)}")

        col_names = {col.id.value for col in table.columns}
        if spec.column not in col_names:
            raise ValueError(
                f"Column '{spec.column}' not found in table '{table.id.value}'. "
                f"Available columns: {sorted(col_names)}"
            )

        # ------------------------------------------------------------------
        # 1. Load & parse the lookup workbook
        # ------------------------------------------------------------------
        workbook = self._reader.read(spec.lookup_file)
        lookup_tables = self._parser.parse(workbook.sheets[0])
        if not lookup_tables:
            raise ValueError(f"No tables found in lookup file '{spec.lookup_file}'.")
        lookup_table = lookup_tables[0]

        # ------------------------------------------------------------------
        # 2. Validate that the required columns exist in the lookup table
        # ------------------------------------------------------------------
        lookup_col_names = {col.id.value for col in lookup_table.columns}

        if spec.match_on not in lookup_col_names:
            raise ValueError(
                f"match_on column '{spec.match_on}' not found in lookup file "
                f"'{spec.lookup_file}'. Available columns: {sorted(lookup_col_names)}"
            )
        if spec.take_value not in lookup_col_names:
            raise ValueError(
                f"take_value column '{spec.take_value}' not found in lookup file "
                f"'{spec.lookup_file}'. Available columns: {sorted(lookup_col_names)}"
            )

        # ------------------------------------------------------------------
        # 3. Build lookup dict: match_on_value → take_value_value
        # ------------------------------------------------------------------
        num_lookup_rows = max((len(col.cells) for col in lookup_table.columns), default=0)
        lookup_row_contexts: list[dict[str, Any]] = [{} for _ in range(num_lookup_rows)]
        for col in lookup_table.columns:
            for cell in col.cells:
                lookup_row_contexts[cell.position.row][col.id.value] = cell.value

        lookup_dict: dict[Any, Any] = {
            ctx[spec.match_on]: ctx[spec.take_value]
            for ctx in lookup_row_contexts
            if spec.match_on in ctx and spec.take_value in ctx
        }

        # ------------------------------------------------------------------
        # 4. Apply join to source table
        # ------------------------------------------------------------------
        # Build a row-oriented view of the source table for fast access
        num_source_rows = max((len(col.cells) for col in table.columns), default=0)
        source_row_contexts: list[dict[str, Any]] = [{} for _ in range(num_source_rows)]
        for col in table.columns:
            for cell in col.cells:
                source_row_contexts[cell.position.row][col.id.value] = cell.value

        changes: list[FixChange] = []
        new_columns: list[Column] = []

        for col in table.columns:
            if col.id.value != spec.column:
                new_columns.append(col)
                continue

            new_cells: list[Cell] = []
            for cell in col.cells:
                row_ctx = source_row_contexts[cell.position.row]
                join_key = row_ctx.get(spec.match_on)

                if join_key not in lookup_dict:
                    # No match — leave cell unchanged, no FixChange
                    new_cells.append(cell)
                    continue

                lookup_value = lookup_dict[join_key]
                current_value = cell.value
                computed: Any = spec.template.format(
                    lookup_value=lookup_value,
                    current_value=current_value,
                )

                if computed == current_value:
                    new_cells.append(cell)
                else:
                    changes.append(
                        FixChange(
                            table_id=table.id,
                            row_index=cell.position.row,
                            column_name=col.id.value,
                            before=current_value,
                            after=computed,
                        )
                    )
                    new_cells.append(Cell(position=cell.position, value=computed))

            new_columns.append(Column(id=col.id, cells=tuple(new_cells)))

        return Table(id=table.id, columns=tuple(new_columns)), changes
