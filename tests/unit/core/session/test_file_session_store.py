from pathlib import Path

import pytest

from reconciler.core.domain.entities import Cell, Sheet, Workbook
from reconciler.core.domain.value_objects import CellPosition
from reconciler.core.session.exceptions import SessionNotFoundError
from reconciler.core.session.file_session_store import FileSessionStore


def _make_workbook(sheet_name: str = "Sheet1", values: list[object] | None = None) -> Workbook:
    if values is None:
        values = ["Alice", 42, 3.14, None]
    cells = tuple(Cell(CellPosition(i, 0), v) for i, v in enumerate(values))
    return Workbook(sheets=(Sheet(name=sheet_name, raw_cells=cells),))


def _make_store(tmp_path: Path) -> FileSessionStore:
    return FileSessionStore(base_path=tmp_path)


class TestExists:
    def test_returns_false_when_no_session(self, tmp_path: Path) -> None:
        store = _make_store(tmp_path)
        assert store.exists() is False

    def test_returns_true_after_save(self, tmp_path: Path) -> None:
        store = _make_store(tmp_path)
        store.save(_make_workbook(), source_paths=[])
        assert store.exists() is True


class TestSave:
    def test_creates_reconciler_directory(self, tmp_path: Path) -> None:
        store = _make_store(tmp_path)
        store.save(_make_workbook(), source_paths=[])
        assert (tmp_path / ".reconciler").is_dir()

    def test_creates_session_json(self, tmp_path: Path) -> None:
        store = _make_store(tmp_path)
        store.save(_make_workbook(), source_paths=[])
        assert (tmp_path / ".reconciler" / "session.json").is_file()

    def test_creates_parquet_per_sheet(self, tmp_path: Path) -> None:
        wb = Workbook(
            sheets=(
                Sheet(name="Alpha", raw_cells=()),
                Sheet(name="Beta", raw_cells=()),
            )
        )
        store = _make_store(tmp_path)
        store.save(wb, source_paths=[])
        data_dir = tmp_path / ".reconciler" / "data"
        assert data_dir.is_dir()
        parquet_files = list(data_dir.glob("*.parquet"))
        assert len(parquet_files) == 2

    def test_records_source_paths_in_json(self, tmp_path: Path) -> None:
        import json

        src = tmp_path / "file.xlsx"
        src.touch()
        store = _make_store(tmp_path)
        store.save(_make_workbook(), source_paths=[src])
        data = json.loads((tmp_path / ".reconciler" / "session.json").read_text())
        assert str(src) in data["source_paths"]


class TestLoad:
    def test_raises_when_no_session(self, tmp_path: Path) -> None:
        store = _make_store(tmp_path)
        with pytest.raises(SessionNotFoundError):
            store.load()

    def test_round_trip_preserves_sheet_name(self, tmp_path: Path) -> None:
        store = _make_store(tmp_path)
        store.save(_make_workbook("MySheet"), source_paths=[])
        wb = store.load()
        assert wb.sheets[0].name == "MySheet"

    def test_round_trip_preserves_sheet_count(self, tmp_path: Path) -> None:
        wb = Workbook(
            sheets=(
                Sheet(name="A", raw_cells=()),
                Sheet(name="B", raw_cells=()),
            )
        )
        store = _make_store(tmp_path)
        store.save(wb, source_paths=[])
        loaded = store.load()
        assert len(loaded.sheets) == 2

    def test_round_trip_preserves_string_value(self, tmp_path: Path) -> None:
        wb = _make_workbook(values=["hello"])
        store = _make_store(tmp_path)
        store.save(wb, source_paths=[])
        loaded = store.load()
        assert loaded.sheets[0].raw_cells[0].value == "hello"

    def test_round_trip_preserves_integer_value(self, tmp_path: Path) -> None:
        wb = _make_workbook(values=[42])
        store = _make_store(tmp_path)
        store.save(wb, source_paths=[])
        loaded = store.load()
        assert loaded.sheets[0].raw_cells[0].value == 42

    def test_round_trip_preserves_float_value(self, tmp_path: Path) -> None:
        wb = _make_workbook(values=[3.14])
        store = _make_store(tmp_path)
        store.save(wb, source_paths=[])
        loaded = store.load()
        assert loaded.sheets[0].raw_cells[0].value == pytest.approx(3.14)

    def test_round_trip_preserves_none_value(self, tmp_path: Path) -> None:
        wb = _make_workbook(values=[None])
        store = _make_store(tmp_path)
        store.save(wb, source_paths=[])
        loaded = store.load()
        assert loaded.sheets[0].raw_cells[0].value is None

    def test_round_trip_preserves_cell_positions(self, tmp_path: Path) -> None:
        cells = (
            Cell(CellPosition(0, 0), "A"),
            Cell(CellPosition(0, 1), "B"),
            Cell(CellPosition(1, 0), "C"),
        )
        wb = Workbook(sheets=(Sheet(name="S", raw_cells=cells),))
        store = _make_store(tmp_path)
        store.save(wb, source_paths=[])
        loaded = store.load()
        loaded_cells = loaded.sheets[0].raw_cells
        assert loaded_cells[0].position == CellPosition(0, 0)
        assert loaded_cells[1].position == CellPosition(0, 1)
        assert loaded_cells[2].position == CellPosition(1, 0)

    def test_round_trip_empty_sheet(self, tmp_path: Path) -> None:
        wb = Workbook(sheets=(Sheet(name="Empty", raw_cells=()),))
        store = _make_store(tmp_path)
        store.save(wb, source_paths=[])
        loaded = store.load()
        assert loaded.sheets[0].raw_cells == ()


class TestClear:
    def test_removes_reconciler_directory(self, tmp_path: Path) -> None:
        store = _make_store(tmp_path)
        store.save(_make_workbook(), source_paths=[])
        store.clear()
        assert not (tmp_path / ".reconciler").exists()

    def test_clear_when_no_session_does_not_raise(self, tmp_path: Path) -> None:
        store = _make_store(tmp_path)
        store.clear()  # must not raise

    def test_exists_false_after_clear(self, tmp_path: Path) -> None:
        store = _make_store(tmp_path)
        store.save(_make_workbook(), source_paths=[])
        store.clear()
        assert store.exists() is False


class TestIsStale:
    def test_returns_false_placeholder(self, tmp_path: Path) -> None:
        store = _make_store(tmp_path)
        store.save(_make_workbook(), source_paths=[])
        assert store.is_stale({}) is False


class TestDoesNotPolluteCwd:
    def test_save_does_not_create_reconciler_in_cwd(self, tmp_path: Path) -> None:
        store = _make_store(tmp_path)
        store.save(_make_workbook(), source_paths=[])
        assert not Path(".reconciler").exists()


class TestGetSourcePaths:
    def test_returns_source_paths(self, tmp_path: Path) -> None:
        store = _make_store(tmp_path)
        store.save(_make_workbook(), source_paths=[tmp_path / "file.xlsx"])
        paths = store.get_source_paths()
        assert paths == [tmp_path / "file.xlsx"]

    def test_raises_when_no_session(self, tmp_path: Path) -> None:
        import pytest

        from reconciler.core.session.exceptions import SessionNotFoundError

        store = _make_store(tmp_path)
        with pytest.raises(SessionNotFoundError):
            store.get_source_paths()
