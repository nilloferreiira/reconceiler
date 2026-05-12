from __future__ import annotations

from dataclasses import dataclass, field

from reconciler.core.domain.entities import Cell, Sheet, Workbook
from reconciler.core.domain.protocols import FixChange, SessionStore, TableParser
from reconciler.core.domain.update_specs import UpdateSpec


@dataclass(frozen=True)
class UpdateResult:
    changes: list[FixChange] = field(default_factory=list)


class UpdateUseCase:
    """Apply an ``UpdateSpec`` to the appropriate table and persist the result.

    Orchestrates:
    1. Stale-session guard (``session.check_stale()``).
    2. Load workbook and parse sheets.
    3. Locate the target table by ``spec.table_id``.
    4. Delegate update logic to ``dispatcher.dispatch()``.
    5. Reconstruct the workbook and call ``session.save()`` exactly once.
    """

    def __init__(
        self,
        session: SessionStore,
        parser: TableParser,
        dispatcher: object,  # UpdaterDispatcher — typed as object to avoid circular import
        spec: UpdateSpec,
    ) -> None:
        self._session = session
        self._parser = parser
        self._dispatcher = dispatcher
        self._spec = spec

    def execute(self) -> UpdateResult:
        self._session.check_stale()
        source_paths = self._session.get_source_paths()
        workbook = self._session.load()

        all_changes: list[FixChange] = []
        new_sheets: list[Sheet] = []

        for sheet in workbook.sheets:
            tables = self._parser.parse(sheet)
            current_tables = list(tables)

            for idx, table in enumerate(tables):
                if table.id != self._spec.table_id:
                    current_tables[idx] = table
                    continue

                updated_table, changes = self._dispatcher.dispatch(table, self._spec)  # type: ignore[union-attr]
                all_changes.extend(changes)
                current_tables[idx] = updated_table

            raw_cells: list[Cell] = []
            for t in current_tables:
                for col in t.columns:
                    for cell in col.cells:
                        raw_cells.append(cell)
            new_sheets.append(Sheet(name=sheet.name, raw_cells=tuple(raw_cells)))

        new_workbook = Workbook(sheets=tuple(new_sheets))
        self._session.save(new_workbook, source_paths)

        return UpdateResult(changes=all_changes)
