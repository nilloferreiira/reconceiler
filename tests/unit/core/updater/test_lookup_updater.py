from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from reconciler.core.domain.entities import Cell, Column, Sheet, Table, Workbook
from reconciler.core.domain.protocols import FixChange, TableParser, WorkbookReader
from reconciler.core.domain.update_specs import LookupUpdateSpec
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
from reconciler.core.updater.lookup import LookupUpdater

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_table(
    table_id: str,
    col_names: list[str],
    rows: list[list[object]],
) -> Table:
    """Build a Table from column names and row-oriented data."""
    columns: list[Column] = []
    for ci, name in enumerate(col_names):
        cells = tuple(Cell(CellPosition(ri, ci), rows[ri][ci]) for ri in range(len(rows)))
        columns.append(Column(id=ColumnId(name), cells=cells))
    return Table(id=TableId(table_id), columns=tuple(columns))


def _make_workbook_with_table(
    col_names: list[str],
    rows: list[list[object]],
) -> tuple[Workbook, Table]:
    """Return a Workbook (with one Sheet) and the parsed Table it will yield."""
    lookup_table = _make_table("lookup", col_names, rows)
    # Sheet content doesn't matter — parser is mocked to return lookup_table
    sheet = Sheet(name="Sheet1", raw_cells=())
    workbook = Workbook(sheets=(sheet,))
    return workbook, lookup_table


def _make_reader_and_parser(
    col_names: list[str],
    rows: list[list[object]],
) -> tuple[WorkbookReader, TableParser, Table]:
    """Create mocked reader/parser that return a lookup table from given data."""
    workbook, lookup_table = _make_workbook_with_table(col_names, rows)

    reader = MagicMock(spec=WorkbookReader)
    reader.read.return_value = workbook

    parser = MagicMock(spec=TableParser)
    parser.parse.return_value = [lookup_table]

    return reader, parser, lookup_table


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestLookupUpdater:
    # ------------------------------------------------------------------
    # 1. Basic fill: row with matching key gets the looked-up value
    # ------------------------------------------------------------------

    def test_basic_fill_matching_key_updates_target_column(self) -> None:
        """Rows with a key present in the lookup file get their target column
        replaced by the corresponding lookup value."""
        source = _make_table(
            "T1",
            ["student_id", "grade"],
            [["S001", ""], ["S002", ""]],
        )
        reader, parser, _ = _make_reader_and_parser(
            ["student_id", "final_grade"],
            [["S001", "A"], ["S002", "B+"]],
        )
        spec = LookupUpdateSpec(
            table_id=TableId("T1"),
            column="grade",
            lookup_file=Path("grades.xlsx"),
            match_on="student_id",
            take_value="final_grade",
        )
        updater = LookupUpdater(reader=reader, parser=parser)
        new_table, changes = updater.apply(source, spec)

        grade_col = next(c for c in new_table.columns if c.id.value == "grade")
        assert grade_col.cells[0].value == "A"
        assert grade_col.cells[1].value == "B+"
        assert len(changes) == 2
        assert all(isinstance(ch, FixChange) for ch in changes)

    def test_basic_fill_change_has_correct_before_after(self) -> None:
        source = _make_table(
            "T1",
            ["id", "label"],
            [["X1", "old"]],
        )
        reader, parser, _ = _make_reader_and_parser(
            ["id", "name"],
            [["X1", "NewLabel"]],
        )
        spec = LookupUpdateSpec(
            table_id=TableId("T1"),
            column="label",
            lookup_file=Path("lookup.xlsx"),
            match_on="id",
            take_value="name",
        )
        updater = LookupUpdater(reader=reader, parser=parser)
        _, changes = updater.apply(source, spec)

        assert len(changes) == 1
        assert changes[0].before == "old"
        assert changes[0].after == "NewLabel"
        assert changes[0].column_name == "label"
        assert changes[0].row_index == 0

    # ------------------------------------------------------------------
    # 2. Custom template: {lookup_value} and {current_value} both work
    # ------------------------------------------------------------------

    def test_custom_template_with_both_placeholders(self) -> None:
        """`{lookup_value} ({current_value})` should interpolate both sides."""
        source = _make_table(
            "T1",
            ["code", "description"],
            [["C01", "legacy desc"]],
        )
        reader, parser, _ = _make_reader_and_parser(
            ["code", "new_desc"],
            [["C01", "Modern Desc"]],
        )
        spec = LookupUpdateSpec(
            table_id=TableId("T1"),
            column="description",
            lookup_file=Path("lookup.xlsx"),
            match_on="code",
            take_value="new_desc",
            template="{lookup_value} ({current_value})",
        )
        updater = LookupUpdater(reader=reader, parser=parser)
        new_table, changes = updater.apply(source, spec)

        desc_col = next(c for c in new_table.columns if c.id.value == "description")
        assert desc_col.cells[0].value == "Modern Desc (legacy desc)"
        assert len(changes) == 1

    def test_default_template_uses_lookup_value_only(self) -> None:
        source = _make_table("T1", ["key", "val"], [["k1", "old"]])
        reader, parser, _ = _make_reader_and_parser(
            ["key", "replacement"],
            [["k1", "fresh"]],
        )
        spec = LookupUpdateSpec(
            table_id=TableId("T1"),
            column="val",
            lookup_file=Path("lookup.xlsx"),
            match_on="key",
            take_value="replacement",
            # template left at default: "{lookup_value}"
        )
        updater = LookupUpdater(reader=reader, parser=parser)
        new_table, _ = updater.apply(source, spec)

        val_col = next(c for c in new_table.columns if c.id.value == "val")
        assert val_col.cells[0].value == "fresh"

    # ------------------------------------------------------------------
    # 3. Missing key skips: row unchanged, no FixChange
    # ------------------------------------------------------------------

    def test_missing_key_row_is_unchanged_no_fix_change(self) -> None:
        """When the join key is not in the lookup table the row is left as-is."""
        source = _make_table(
            "T1",
            ["id", "label"],
            [["KNOWN", "old"], ["UNKNOWN", "keep"]],
        )
        reader, parser, _ = _make_reader_and_parser(
            ["id", "label"],
            [["KNOWN", "new_value"]],  # "UNKNOWN" not present
        )
        spec = LookupUpdateSpec(
            table_id=TableId("T1"),
            column="label",
            lookup_file=Path("lookup.xlsx"),
            match_on="id",
            take_value="label",
        )
        updater = LookupUpdater(reader=reader, parser=parser)
        new_table, changes = updater.apply(source, spec)

        label_col = next(c for c in new_table.columns if c.id.value == "label")
        # Row 0: matched → updated
        assert label_col.cells[0].value == "new_value"
        # Row 1: not matched → unchanged
        assert label_col.cells[1].value == "keep"
        # Only one FixChange for the matched row
        assert len(changes) == 1
        assert changes[0].row_index == 0

    def test_no_match_emits_zero_changes(self) -> None:
        source = _make_table("T1", ["id", "val"], [["A", "x"], ["B", "y"]])
        reader, parser, _ = _make_reader_and_parser(
            ["id", "val"],
            [["Z", "irrelevant"]],
        )
        spec = LookupUpdateSpec(
            table_id=TableId("T1"),
            column="val",
            lookup_file=Path("lookup.xlsx"),
            match_on="id",
            take_value="val",
        )

        updater = LookupUpdater(reader=reader, parser=parser)
        _, changes = updater.apply(source, spec)

        assert changes == []

    # ------------------------------------------------------------------
    # 4. Immutability: original table unchanged after apply()
    # ------------------------------------------------------------------

    def test_original_table_not_mutated(self) -> None:
        source = _make_table(
            "T1",
            ["id", "label"],
            [["K1", "original"]],
        )
        original_label = source.columns[1].cells[0].value

        reader, parser, _ = _make_reader_and_parser(
            ["id", "label"],
            [["K1", "updated"]],
        )
        spec = LookupUpdateSpec(
            table_id=TableId("T1"),
            column="label",
            lookup_file=Path("lookup.xlsx"),
            match_on="id",
            take_value="label",
        )
        updater = LookupUpdater(reader=reader, parser=parser)
        updater.apply(source, spec)

        # source must be untouched (frozen dataclasses protect this, but we verify explicitly)
        assert source.columns[1].cells[0].value == original_label

    # ------------------------------------------------------------------
    # 5. Missing target column in source table raises ValueError
    # ------------------------------------------------------------------

    def test_missing_target_column_in_source_raises_value_error(self) -> None:
        """If spec.column is absent from the source table, raise ValueError."""
        source = _make_table("T1", ["id", "val"], [["k1", "x"]])
        reader, parser, _ = _make_reader_and_parser(
            ["id", "replacement"],
            [["k1", "y"]],
        )
        spec = LookupUpdateSpec(
            table_id=TableId("T1"),
            column="nonexistent_col",  # ← absent in source table
            lookup_file=Path("lookup.xlsx"),
            match_on="id",
            take_value="replacement",
        )
        updater = LookupUpdater(reader=reader, parser=parser)
        with pytest.raises(ValueError, match="nonexistent_col"):
            updater.apply(source, spec)

    # ------------------------------------------------------------------
    # 7. Missing match_on column in lookup raises ValueError
    # ------------------------------------------------------------------

    def test_missing_match_on_column_in_lookup_raises_value_error(self) -> None:
        """If spec.match_on is absent from the lookup table, raise ValueError."""
        source = _make_table("T1", ["id", "val"], [["k1", ""]])
        reader, parser, _ = _make_reader_and_parser(
            ["other_col", "val"],  # "id" / match_on column missing
            [["something", "x"]],
        )
        spec = LookupUpdateSpec(
            table_id=TableId("T1"),
            column="val",
            lookup_file=Path("lookup.xlsx"),
            match_on="id",  # ← absent in lookup
            take_value="val",
        )
        updater = LookupUpdater(reader=reader, parser=parser)
        with pytest.raises(ValueError, match="match_on"):
            updater.apply(source, spec)

    # ------------------------------------------------------------------
    # 8. Missing take_value column in lookup raises ValueError
    # ------------------------------------------------------------------

    def test_missing_take_value_column_in_lookup_raises_value_error(self) -> None:
        """If spec.take_value is absent from the lookup table, raise ValueError."""
        source = _make_table("T1", ["id", "val"], [["k1", ""]])
        reader, parser, _ = _make_reader_and_parser(
            ["id", "other_col"],  # "val" / take_value column missing
            [["k1", "x"]],
        )
        spec = LookupUpdateSpec(
            table_id=TableId("T1"),
            column="val",
            lookup_file=Path("lookup.xlsx"),
            match_on="id",
            take_value="val",  # ← absent in lookup
        )
        updater = LookupUpdater(reader=reader, parser=parser)
        with pytest.raises(ValueError, match="take_value"):
            updater.apply(source, spec)

    # ------------------------------------------------------------------
    # 9. reader.read called with spec.lookup_file path
    # ------------------------------------------------------------------

    def test_reader_called_with_lookup_file_path(self) -> None:
        source = _make_table("T1", ["id", "val"], [["k1", ""]])
        reader, parser, _ = _make_reader_and_parser(
            ["id", "val"],
            [["k1", "result"]],
        )
        lookup_path = Path("my_lookup.xlsx")
        spec = LookupUpdateSpec(
            table_id=TableId("T1"),
            column="val",
            lookup_file=lookup_path,
            match_on="id",
            take_value="val",
        )
        updater = LookupUpdater(reader=reader, parser=parser)
        updater.apply(source, spec)

        reader.read.assert_called_once_with(lookup_path)

    # ------------------------------------------------------------------
    # 10. No change emitted when looked-up value equals current value
    # ------------------------------------------------------------------

    def test_no_change_when_values_already_match(self) -> None:
        source = _make_table("T1", ["id", "val"], [["k1", "same_value"]])
        reader, parser, _ = _make_reader_and_parser(
            ["id", "val"],
            [["k1", "same_value"]],
        )
        spec = LookupUpdateSpec(
            table_id=TableId("T1"),
            column="val",
            lookup_file=Path("lookup.xlsx"),
            match_on="id",
            take_value="val",
        )
        updater = LookupUpdater(reader=reader, parser=parser)
        _, changes = updater.apply(source, spec)

        assert changes == []


class TestUpdaterDispatcherWithLookup:
    """Verify that UpdaterDispatcher correctly routes LookupUpdateSpec after PR-5."""

    def test_dispatch_lookup_spec_no_longer_raises(self) -> None:
        """After PR-5, LookupUpdateSpec must NOT raise NotImplementedError."""
        from reconciler.core.updater.dispatcher import UpdaterDispatcher

        source = _make_table("T1", ["id", "val"], [["k1", "old"]])
        reader, parser, _ = _make_reader_and_parser(
            ["id", "val"],
            [["k1", "new"]],
        )
        spec = LookupUpdateSpec(
            table_id=TableId("T1"),
            column="val",
            lookup_file=Path("lookup.xlsx"),
            match_on="id",
            take_value="val",
        )
        dispatcher = UpdaterDispatcher(reader=reader, parser=parser)
        new_table, changes = dispatcher.dispatch(source, spec)

        val_col = next(c for c in new_table.columns if c.id.value == "val")
        assert val_col.cells[0].value == "new"
        assert len(changes) == 1

    def test_dispatch_lookup_spec_raises_value_error_without_reader(self) -> None:
        """Dispatcher without reader/parser raises ValueError for LookupUpdateSpec."""
        from reconciler.core.updater.dispatcher import UpdaterDispatcher

        source = _make_table("T1", ["id", "val"], [["k1", "old"]])
        spec = LookupUpdateSpec(
            table_id=TableId("T1"),
            column="val",
            lookup_file=Path("lookup.xlsx"),
            match_on="id",
            take_value="val",
        )
        dispatcher = UpdaterDispatcher()  # no reader / parser
        with pytest.raises(ValueError, match="reader"):
            dispatcher.dispatch(source, spec)
