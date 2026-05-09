from __future__ import annotations

from reconciler.core.domain.entities import Cell, Column, Sheet, Table
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
from reconciler.core.parsers.header_detector import HeaderDetector


class ExcelTableParser:
    def __init__(self) -> None:
        self._detector = HeaderDetector()

    def parse(self, sheet: Sheet) -> list[Table]:
        cells_by_row: dict[int, list[Cell]] = {}
        for cell in sheet.raw_cells:
            cells_by_row.setdefault(cell.position.row, []).append(cell)

        if not cells_by_row:
            return []

        segments = _split_into_segments(cells_by_row)

        tables: list[Table] = []
        for i, segment in enumerate(segments):
            flat = [c for cells in segment.values() for c in cells]
            mini = Sheet(name=sheet.name, raw_cells=tuple(flat))
            header_idx = self._detector.detect(mini)
            if header_idx is None:
                continue
            table = _build_table(segment, header_idx, f"{sheet.name}_table_{i}")
            if table is not None:
                tables.append(table)

        return tables


def _split_into_segments(
    cells_by_row: dict[int, list[Cell]],
) -> list[dict[int, list[Cell]]]:
    segments: list[dict[int, list[Cell]]] = []
    current: dict[int, list[Cell]] = {}

    for row_idx in sorted(cells_by_row):
        row_cells = cells_by_row[row_idx]
        if all(c.value is None for c in row_cells):
            if current:
                segments.append(current)
                current = {}
        else:
            current[row_idx] = row_cells

    if current:
        segments.append(current)

    return segments


def _build_table(
    segment: dict[int, list[Cell]], header_row_idx: int, table_id: str
) -> Table | None:
    header_cells = sorted(segment.get(header_row_idx, []), key=lambda c: c.position.col)
    if not header_cells:
        return None

    data_row_indices = sorted(r for r in segment if r > header_row_idx)

    # Index data cells by (row, col)
    data_index: dict[tuple[int, int], Cell] = {
        (c.position.row, c.position.col): c
        for row_idx in data_row_indices
        for c in segment[row_idx]
    }

    seen: dict[str, int] = {}
    columns: list[Column] = []
    for hcell in header_cells:
        col_idx = hcell.position.col
        raw = str(hcell.value) if hcell.value is not None else f"column_{col_idx}"
        if raw in seen:
            seen[raw] += 1
            col_name = f"{raw}_{seen[raw]}"
        else:
            seen[raw] = 0
            col_name = raw

        col_cells = tuple(
            data_index.get(
                (r, col_idx), Cell(position=CellPosition(row=r, col=col_idx), value=None)
            )
            for r in data_row_indices
        )
        columns.append(Column(id=ColumnId(col_name), cells=col_cells))

    return Table(id=TableId(table_id), columns=tuple(columns))
