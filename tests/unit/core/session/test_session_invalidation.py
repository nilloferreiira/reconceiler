from pathlib import Path

import pytest

from reconciler.core.domain.entities import Sheet, Workbook
from reconciler.core.session.exceptions import SessionNotFoundError, StaleSessionError
from reconciler.core.session.file_session_store import FileSessionStore
from reconciler.core.session.hashing import compute_file_hash


def _empty_workbook() -> Workbook:
    return Workbook(sheets=(Sheet(name="S", raw_cells=()),))


def _make_store(tmp_path: Path) -> FileSessionStore:
    return FileSessionStore(base_path=tmp_path)


class TestIsStale:
    def test_not_stale_when_hashes_match(self, tmp_path: Path) -> None:
        src = tmp_path / "data.xlsx"
        src.write_bytes(b"original content")
        h = compute_file_hash(src)

        store = _make_store(tmp_path)
        store.save(_empty_workbook(), source_paths=[src])
        store.record_hashes({src: h})

        assert store.is_stale({src: h}) is False

    def test_stale_when_hash_differs(self, tmp_path: Path) -> None:
        src = tmp_path / "data.xlsx"
        src.write_bytes(b"original")
        h_original = compute_file_hash(src)

        store = _make_store(tmp_path)
        store.save(_empty_workbook(), source_paths=[src])
        store.record_hashes({src: h_original})

        src.write_bytes(b"modified!")
        h_new = compute_file_hash(src)

        assert store.is_stale({src: h_new}) is True

    def test_stale_when_source_file_missing_from_current(self, tmp_path: Path) -> None:
        src = tmp_path / "data.xlsx"
        src.write_bytes(b"content")
        h = compute_file_hash(src)

        store = _make_store(tmp_path)
        store.save(_empty_workbook(), source_paths=[src])
        store.record_hashes({src: h})

        assert store.is_stale({}) is True

    def test_not_found_raises_session_not_found_error(self, tmp_path: Path) -> None:
        store = _make_store(tmp_path)
        with pytest.raises(SessionNotFoundError):
            store.is_stale({})

    def test_raises_stale_session_error_on_mismatch(self, tmp_path: Path) -> None:
        src = tmp_path / "data.xlsx"
        src.write_bytes(b"v1")
        h1 = compute_file_hash(src)

        store = _make_store(tmp_path)
        store.save(_empty_workbook(), source_paths=[src])
        store.record_hashes({src: h1})

        src.write_bytes(b"v2")
        h2 = compute_file_hash(src)

        with pytest.raises(StaleSessionError):
            store.raise_if_stale({src: h2})

    def test_record_hashes_raises_when_no_session(self, tmp_path: Path) -> None:
        store = _make_store(tmp_path)
        src = tmp_path / "f.xlsx"
        src.write_bytes(b"x")
        with pytest.raises(SessionNotFoundError):
            store.record_hashes({src: compute_file_hash(src)})

    def test_hashes_persisted_in_session_json(self, tmp_path: Path) -> None:
        import json

        src = tmp_path / "f.xlsx"
        src.write_bytes(b"data")
        h = compute_file_hash(src)

        store = _make_store(tmp_path)
        store.save(_empty_workbook(), source_paths=[src])
        store.record_hashes({src: h})

        data = json.loads((tmp_path / ".reconciler" / "session.json").read_text())
        assert str(src) in data["source_hashes"]
        assert data["source_hashes"][str(src)] == h.value
