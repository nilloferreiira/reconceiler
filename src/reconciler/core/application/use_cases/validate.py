from __future__ import annotations

from dataclasses import dataclass, field

from reconciler.core.domain.issues import Issue
from reconciler.core.domain.protocols import SessionStore, TableParser, Validator


@dataclass(frozen=True)
class ValidateResult:
    issues: list[Issue] = field(default_factory=list)


class ValidateUseCase:
    def __init__(
        self,
        session: SessionStore,
        parser: TableParser,
        validators: list[Validator],
    ) -> None:
        self._session = session
        self._parser = parser
        self._validators = validators

    def execute(self) -> ValidateResult:
        self._session.check_stale()
        workbook = self._session.load()

        issues: list[Issue] = []
        for sheet in workbook.sheets:
            tables = self._parser.parse(sheet)
            for table in tables:
                for validator in self._validators:
                    issues.extend(validator.validate(table))

        return ValidateResult(issues=issues)
