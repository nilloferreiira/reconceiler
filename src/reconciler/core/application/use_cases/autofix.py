from __future__ import annotations

from dataclasses import dataclass, field

from reconciler.core.domain.entities import Cell, Sheet, Workbook
from reconciler.core.domain.protocols import (
    AutoFixer,
    FixChange,
    SessionStore,
    TableParser,
    Validator,
)


@dataclass(frozen=True)
class AutoFixResult:
    changes: list[FixChange] = field(default_factory=list)


class AutoFixUseCase:
    def __init__(
        self,
        session: SessionStore,
        parser: TableParser,
        validators: list[Validator],
        fixers: list[AutoFixer],
    ) -> None:
        self._session = session
        self._parser = parser
        self._validators = validators
        self._fixers = fixers

    def execute(self) -> AutoFixResult:
        self._session.check_stale()
        source_paths = self._session.get_source_paths()
        workbook = self._session.load()

        all_changes: list[FixChange] = []
        new_sheets: list[Sheet] = []

        for sheet in workbook.sheets:
            tables = self._parser.parse(sheet)
            current_tables = list(tables)

            for idx, table in enumerate(tables):
                issues = []
                for validator in self._validators:
                    issues.extend(validator.validate(table))

                current = table
                for fixer in self._fixers:
                    current, changes = fixer.fix(current, issues)
                    all_changes.extend(changes)
                current_tables[idx] = current

            raw_cells: list[Cell] = []
            for t in current_tables:
                for col in t.columns:
                    for cell in col.cells:
                        raw_cells.append(cell)
            new_sheets.append(Sheet(name=sheet.name, raw_cells=tuple(raw_cells)))

        new_workbook = Workbook(sheets=tuple(new_sheets))
        self._session.save(new_workbook, source_paths)

        return AutoFixResult(changes=all_changes)
