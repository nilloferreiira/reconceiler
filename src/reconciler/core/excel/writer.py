from __future__ import annotations

from pathlib import Path

import openpyxl  # type: ignore[import-untyped]

from reconciler.core.domain.entities import Workbook


class ExcelWriter:
    def write(self, workbook: Workbook, path: Path, *, overwrite: bool = False) -> None:
        if path.exists() and not overwrite:
            raise FileExistsError(f"File already exists: {path}. Pass overwrite=True to replace.")

        wb = openpyxl.Workbook()
        default_sheet = wb.active
        if default_sheet is not None:
            wb.remove(default_sheet)

        for sheet in workbook.sheets:
            ws = wb.create_sheet(title=sheet.name)
            for cell in sheet.raw_cells:
                ws.cell(
                    row=cell.position.row + 1,
                    column=cell.position.col + 1,
                    value=cell.value,
                )

        wb.save(path)
