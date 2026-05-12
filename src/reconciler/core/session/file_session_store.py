from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

from reconciler.core.domain.entities import Cell, Sheet, Workbook
from reconciler.core.domain.value_objects import CellPosition, FileHash
from reconciler.core.session.exceptions import SessionNotFoundError, StaleSessionError
from reconciler.core.session.hashing import compute_file_hash

_SESSION_DIR = ".reconciler"
_SESSION_FILE = "session.json"
_DATA_DIR = "data"
_VERSION = "0.1.0"


class FileSessionStore:
    def __init__(self, base_path: Path) -> None:
        self._base = base_path
        self._session_dir = base_path / _SESSION_DIR
        self._data_dir = self._session_dir / _DATA_DIR
        self._session_file = self._session_dir / _SESSION_FILE

    def exists(self) -> bool:
        return self._session_file.exists()

    def save(self, workbook: Workbook, source_paths: list[Path]) -> None:
        self._session_dir.mkdir(parents=True, exist_ok=True)
        self._data_dir.mkdir(exist_ok=True)

        sheet_entries = []
        for sheet in workbook.sheets:
            rel_parquet = self._save_sheet(sheet)
            sheet_entries.append({"name": sheet.name, "parquet_file": rel_parquet})

        source_hashes = {str(p): compute_file_hash(p).value for p in source_paths if p.exists()}

        session: dict[str, Any] = {
            "version": _VERSION,
            "created_at": datetime.now(tz=UTC).isoformat(),
            "source_paths": [str(p) for p in source_paths],
            "source_hashes": source_hashes,
            "sheets": sheet_entries,
        }
        self._session_file.write_text(json.dumps(session, indent=2), encoding="utf-8")

    def _save_sheet(self, sheet: Sheet) -> str:
        safe_name = sheet.name.replace("/", "_").replace("\\", "_")
        parquet_path = self._data_dir / f"{safe_name}.parquet"

        rows = [cell.position.row for cell in sheet.raw_cells]
        cols = [cell.position.col for cell in sheet.raw_cells]
        values = [json.dumps(cell.value) for cell in sheet.raw_cells]

        table = pa.table(
            {
                "row": pa.array(rows, type=pa.int32()),
                "col": pa.array(cols, type=pa.int32()),
                "value_json": pa.array(values, type=pa.string()),
            }
        )
        pq.write_table(table, parquet_path)  # type: ignore[no-untyped-call]
        return f"{_DATA_DIR}/{safe_name}.parquet"

    def load(self) -> Workbook:
        if not self.exists():
            raise SessionNotFoundError("No session found. Run 'reconciler load <file>' first.")

        session = json.loads(self._session_file.read_text(encoding="utf-8"))
        sheets = [
            self._load_sheet(entry["name"], self._session_dir / entry["parquet_file"])
            for entry in session["sheets"]
        ]
        return Workbook(sheets=tuple(sheets))

    def _load_sheet(self, name: str, parquet_path: Path) -> Sheet:
        table = pq.read_table(parquet_path)  # type: ignore[no-untyped-call]
        rows = table["row"].to_pylist()
        cols = table["col"].to_pylist()
        value_jsons = table["value_json"].to_pylist()

        cells = tuple(
            Cell(position=CellPosition(row=r, col=c), value=json.loads(v))
            for r, c, v in zip(rows, cols, value_jsons, strict=True)
        )
        return Sheet(name=name, raw_cells=cells)

    def clear(self) -> None:
        if self._session_dir.exists():
            shutil.rmtree(self._session_dir)

    def record_hashes(self, hashes: dict[Path, FileHash]) -> None:
        if not self.exists():
            raise SessionNotFoundError("No session to update hashes for.")
        session = json.loads(self._session_file.read_text(encoding="utf-8"))
        session["source_hashes"] = {str(p): h.value for p, h in hashes.items()}
        self._session_file.write_text(json.dumps(session, indent=2), encoding="utf-8")

    def is_stale(self, current_hashes: dict[Path, FileHash]) -> bool:
        if not self.exists():
            raise SessionNotFoundError("No session found. Run 'reconciler load <file>' first.")
        session = json.loads(self._session_file.read_text(encoding="utf-8"))
        saved: dict[str, str] = session.get("source_hashes", {})
        for path, file_hash in saved.items():
            incoming = current_hashes.get(Path(path))
            if incoming is None or incoming.value != file_hash:
                return True
        return False

    def raise_if_stale(self, current_hashes: dict[Path, FileHash]) -> None:
        if self.is_stale(current_hashes):
            raise StaleSessionError(
                "Source files have changed. Run 'reconciler load <file>' again."
            )

    def check_stale(self) -> None:
        if not self.exists():
            raise SessionNotFoundError("No session found. Run 'reconciler load <file>' first.")
        session = json.loads(self._session_file.read_text(encoding="utf-8"))
        source_paths = [Path(p) for p in session.get("source_paths", [])]
        current_hashes = {p: compute_file_hash(p) for p in source_paths if p.exists()}
        self.raise_if_stale(current_hashes)

    def get_source_paths(self) -> list[Path]:
        if not self.exists():
            raise SessionNotFoundError("No session found. Run 'reconciler load <file>' first.")
        session = json.loads(self._session_file.read_text(encoding="utf-8"))
        return [Path(p) for p in session.get("source_paths", [])]

    def get_metadata(self) -> dict[str, Any]:
        if not self.exists():
            raise SessionNotFoundError("No session found. Run 'reconciler load <file>' first.")
        result: dict[str, Any] = json.loads(self._session_file.read_text(encoding="utf-8"))
        return result
