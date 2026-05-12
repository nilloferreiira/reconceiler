"""Tests for FileSessionStore.get_metadata — written BEFORE implementation (TDD)."""

from pathlib import Path

import pytest

from reconciler.core.domain.entities import Cell, Sheet, Workbook
from reconciler.core.domain.value_objects import CellPosition
from reconciler.core.session.exceptions import SessionNotFoundError
from reconciler.core.session.file_session_store import FileSessionStore


def _make_workbook(sheet_name: str = "Sheet1") -> Workbook:
    cells = (Cell(CellPosition(0, 0), "hello"),)
    return Workbook(sheets=(Sheet(name=sheet_name, raw_cells=cells),))


def _make_store(tmp_path: Path) -> FileSessionStore:
    return FileSessionStore(base_path=tmp_path)


class TestGetMetadata:
    def test_raises_session_not_found_when_no_session(self, tmp_path: Path) -> None:
        store = _make_store(tmp_path)
        with pytest.raises(SessionNotFoundError):
            store.get_metadata()

    def test_returns_dict_after_save(self, tmp_path: Path) -> None:
        store = _make_store(tmp_path)
        store.save(_make_workbook(), source_paths=[])
        metadata = store.get_metadata()
        assert isinstance(metadata, dict)

    def test_metadata_contains_version(self, tmp_path: Path) -> None:
        store = _make_store(tmp_path)
        store.save(_make_workbook(), source_paths=[])
        metadata = store.get_metadata()
        assert "version" in metadata

    def test_metadata_contains_created_at(self, tmp_path: Path) -> None:
        store = _make_store(tmp_path)
        store.save(_make_workbook(), source_paths=[])
        metadata = store.get_metadata()
        assert "created_at" in metadata

    def test_metadata_contains_source_paths(self, tmp_path: Path) -> None:
        store = _make_store(tmp_path)
        src = tmp_path / "data.xlsx"
        src.touch()
        store.save(_make_workbook(), source_paths=[src])
        metadata = store.get_metadata()
        assert "source_paths" in metadata
        assert str(src) in metadata["source_paths"]

    def test_metadata_contains_sheets(self, tmp_path: Path) -> None:
        store = _make_store(tmp_path)
        store.save(_make_workbook("MySheet"), source_paths=[])
        metadata = store.get_metadata()
        assert "sheets" in metadata
        sheet_names = [s["name"] for s in metadata["sheets"]]
        assert "MySheet" in sheet_names

    def test_metadata_returns_raw_session_json(self, tmp_path: Path) -> None:
        """get_metadata() must return the parsed JSON exactly as stored."""
        import json

        store = _make_store(tmp_path)
        store.save(_make_workbook(), source_paths=[])
        session_file = tmp_path / ".reconciler" / "session.json"
        expected = json.loads(session_file.read_text(encoding="utf-8"))
        assert store.get_metadata() == expected
