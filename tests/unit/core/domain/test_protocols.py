"""Verify that Protocol stubs can be implemented and are runtime-checkable."""

from pathlib import Path

from reconciler.core.domain.entities import Sheet, Table, Workbook
from reconciler.core.domain.issues import Issue
from reconciler.core.domain.protocols import (
    AutoFixer,
    FixChange,
    SessionStore,
    TableParser,
    Updater,
    Validator,
    WorkbookReader,
    WorkbookWriter,
)
from reconciler.core.domain.value_objects import FileHash, TableId

# ---------------------------------------------------------------------------
# Stub implementations
# ---------------------------------------------------------------------------


class _StubReader:
    def read(self, path: Path) -> Workbook:
        raise NotImplementedError


class _StubWriter:
    def write(self, workbook: Workbook, path: Path, *, overwrite: bool = False) -> None:
        raise NotImplementedError


class _StubSessionStore:
    def save(self, workbook: Workbook, source_paths: list[Path]) -> None:
        raise NotImplementedError

    def load(self) -> Workbook:
        raise NotImplementedError

    def clear(self) -> None:
        raise NotImplementedError

    def exists(self) -> bool:
        raise NotImplementedError

    def is_stale(self, current_hashes: dict[Path, FileHash]) -> bool:
        raise NotImplementedError

    def check_stale(self) -> None:
        raise NotImplementedError

    def get_source_paths(self) -> list[Path]:
        raise NotImplementedError

    def get_metadata(self) -> dict[str, object]:
        raise NotImplementedError


class _StubTableParser:
    def parse(self, sheet: Sheet) -> list[Table]:
        raise NotImplementedError


class _StubValidator:
    def validate(self, table: Table) -> list[Issue]:
        raise NotImplementedError


class _StubAutoFixer:
    def fix(self, table: Table, issues: list[Issue]) -> tuple[Table, list[FixChange]]:
        raise NotImplementedError


class _StubUpdater:
    def apply(self, table: Table, spec: object) -> tuple[Table, list[FixChange]]:
        raise NotImplementedError


# ---------------------------------------------------------------------------
# Protocol isinstance checks (runtime_checkable)
# ---------------------------------------------------------------------------


class TestWorkbookReaderProtocol:
    def test_stub_satisfies_protocol(self) -> None:
        assert isinstance(_StubReader(), WorkbookReader)

    def test_object_without_method_does_not_satisfy(self) -> None:
        assert not isinstance(object(), WorkbookReader)


class TestWorkbookWriterProtocol:
    def test_stub_satisfies_protocol(self) -> None:
        assert isinstance(_StubWriter(), WorkbookWriter)

    def test_object_without_method_does_not_satisfy(self) -> None:
        assert not isinstance(object(), WorkbookWriter)


class TestSessionStoreProtocol:
    def test_stub_satisfies_protocol(self) -> None:
        assert isinstance(_StubSessionStore(), SessionStore)

    def test_object_without_method_does_not_satisfy(self) -> None:
        assert not isinstance(object(), SessionStore)


class TestTableParserProtocol:
    def test_stub_satisfies_protocol(self) -> None:
        assert isinstance(_StubTableParser(), TableParser)

    def test_object_without_method_does_not_satisfy(self) -> None:
        assert not isinstance(object(), TableParser)


class TestValidatorProtocol:
    def test_stub_satisfies_protocol(self) -> None:
        assert isinstance(_StubValidator(), Validator)

    def test_object_without_method_does_not_satisfy(self) -> None:
        assert not isinstance(object(), Validator)


class TestAutoFixerProtocol:
    def test_stub_satisfies_protocol(self) -> None:
        assert isinstance(_StubAutoFixer(), AutoFixer)

    def test_object_without_method_does_not_satisfy(self) -> None:
        assert not isinstance(object(), AutoFixer)


class TestUpdaterProtocol:
    def test_stub_satisfies_protocol(self) -> None:
        assert isinstance(_StubUpdater(), Updater)

    def test_object_without_method_does_not_satisfy(self) -> None:
        assert not isinstance(object(), Updater)


# ---------------------------------------------------------------------------
# FixChange value object
# ---------------------------------------------------------------------------


class TestFixChange:
    def test_construction(self) -> None:
        fc = FixChange(
            table_id=TableId("t1"),
            row_index=0,
            column_name="name",
            before="  João",
            after="João",
        )
        assert fc.before == "  João"
        assert fc.after == "João"

    def test_immutable(self) -> None:
        import pytest

        fc = FixChange(TableId("t"), 0, "col", "a", "b")
        with pytest.raises((AttributeError, TypeError)):
            fc.before = "x"  # type: ignore[misc]

    def test_equality(self) -> None:
        a = FixChange(TableId("t"), 0, "col", "x", "y")
        b = FixChange(TableId("t"), 0, "col", "x", "y")
        assert a == b

    def test_hashable(self) -> None:
        fc = FixChange(TableId("t"), 0, "col", "x", "y")
        assert len({fc, fc}) == 1
