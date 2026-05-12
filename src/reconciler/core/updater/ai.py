from __future__ import annotations

import json
from typing import Any

try:
    import anthropic
except ImportError:  # pragma: no cover
    anthropic = None  # type: ignore[assignment]

from reconciler.core.domain.entities import Cell, Column, Table
from reconciler.core.domain.protocols import FixChange
from reconciler.core.domain.update_specs import AIUpdateSpec
from reconciler.core.domain.value_objects import ColumnId


class AIUpdater:
    """Send column values to Claude via the Anthropic SDK and replace them with the response.

    The model is called with a prompt that describes the transformation the user wants.
    The API must return a JSON array of the same length as the input column; if the
    lengths differ a ``ValueError`` is raised.

    ``anthropic`` is a lazy optional dependency — the module can be imported at any
    time but instantiating :class:`AIUpdater` or calling :meth:`apply` will fail with
    an :exc:`ImportError` if the package is not installed.
    """

    _MODEL = "claude-sonnet-4-6"

    def apply(self, table: Table, spec: AIUpdateSpec) -> tuple[Table, list[FixChange]]:
        """Apply an AI-driven transformation to a column.

        Parameters
        ----------
        table:
            The source table (not mutated).
        spec:
            Describes which column to transform and the natural-language prompt.

        Returns
        -------
        tuple[Table, list[FixChange]]
            A new :class:`Table` with the transformed column and a list of
            :class:`FixChange` records for cells whose value changed.

        Raises
        ------
        ValueError
            If the target column is not found, or if the API response length
            does not match the number of cells in the column ("mismatch").
        """
        if anthropic is None:  # pragma: no cover
            raise ImportError(
                "AIUpdater requires the 'anthropic' package. "
                "Install it with: pip install reconciler[ai]"
            )

        # 1. Locate the target column
        target_col: Column | None = None
        for col in table.columns:
            if col.id.value == spec.column:
                target_col = col
                break
        if target_col is None:
            raise ValueError(
                f"Column '{spec.column}' not found in table '{table.id.value}'. "
                f"Available columns: {[c.id.value for c in table.columns]}"
            )

        # 2. Collect cell values
        values: list[Any] = [cell.value for cell in target_col.cells]

        # 3. Call the Anthropic API
        client = anthropic.Anthropic()
        instruction = (
            "Return ONLY a JSON array of the same length with the transformed values."
            " No other text."
        )
        user_message = (
            f"For each value in the following list, apply this transformation: {spec.prompt}\n"
            f"Values: {json.dumps(values)}\n"
            f"{instruction}"
        )
        response = client.messages.create(
            model=self._MODEL,
            max_tokens=4096,
            messages=[{"role": "user", "content": user_message}],
        )

        # 4. Parse the response
        raw_text: str = response.content[0].text
        new_values: list[Any] = json.loads(raw_text)

        # 5. Validate length
        if len(new_values) != len(values):
            raise ValueError(
                f"API response length mismatch: expected {len(values)} values "
                f"but got {len(new_values)}."
            )

        # 6. Build updated column
        updated_cells = tuple(
            Cell(position=old_cell.position, value=new_val)
            for old_cell, new_val in zip(target_col.cells, new_values, strict=True)
        )
        updated_col = Column(id=ColumnId(spec.column), cells=updated_cells)
        new_columns = tuple(
            updated_col if col.id.value == spec.column else col for col in table.columns
        )
        new_table = Table(id=table.id, columns=new_columns)

        # 7. Emit FixChange for cells that actually changed
        changes: list[FixChange] = [
            FixChange(
                table_id=table.id,
                row_index=old_cell.position.row,
                column_name=spec.column,
                before=old_cell.value,
                after=new_val,
            )
            for old_cell, new_val in zip(target_col.cells, new_values, strict=True)
            if old_cell.value != new_val
        ]

        return new_table, changes
