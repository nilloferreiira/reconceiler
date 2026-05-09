from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from reconciler.core.domain.entities import Cell, Sheet, Workbook
from reconciler.core.domain.value_objects import CellPosition
from reconciler.core.excel.exceptions import InvalidFileError

_SUPPORTED = {".xlsx", ".xlsm", ".xltx", ".xltm"}


class ExcelReader:
    def read(self, path: Path) -> Workbook:
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        if path.suffix.lower() not in _SUPPORTED:
            raise InvalidFileError(
                f"Unsupported file type '{path.suffix}'. Expected one of {_SUPPORTED}."
            )

        excel = pd.ExcelFile(path, engine="openpyxl")
        sheets = tuple(self._read_sheet(excel, str(name)) for name in excel.sheet_names)
        return Workbook(sheets=sheets)

    def _read_sheet(self, excel: pd.ExcelFile, name: str) -> Sheet:
        df: pd.DataFrame = pd.read_excel(excel, sheet_name=name, header=None)
        cells = tuple(
            Cell(
                position=CellPosition(row=int(r), col=c),  # type: ignore[call-overload]
                value=cell_value_to_python(v),
            )
            for r, row in df.iterrows()
            for c, v in enumerate(row)
        )
        return Sheet(name=name, raw_cells=cells)


def cell_value_to_python(value: Any) -> Any:
    """Convert a pandas/numpy cell value to a plain Python type."""
    if isinstance(value, float) and np.isnan(value):
        return None
    if isinstance(value, np.generic):
        return value.item()
    return value
