from __future__ import annotations

from reconciler.core.domain.entities import Table
from reconciler.core.domain.protocols import FixChange, TableParser, WorkbookReader
from reconciler.core.domain.update_specs import (
    AIUpdateSpec,
    LookupUpdateSpec,
    SetUpdateSpec,
    TemplateUpdateSpec,
    UpdateSpec,
)
from reconciler.core.updater.lookup import LookupUpdater
from reconciler.core.updater.set_value import SetValueUpdater
from reconciler.core.updater.template import TemplateUpdater


class UpdaterDispatcher:
    """Route an ``UpdateSpec`` to the appropriate ``Updater`` implementation.

    Handles all four spec types: ``SetUpdateSpec``, ``TemplateUpdateSpec``,
    ``LookupUpdateSpec``, and ``AIUpdateSpec``.
    For ``LookupUpdateSpec``, an injectable ``WorkbookReader`` and
    ``TableParser`` must be supplied at construction time; omitting them
    causes a ``ValueError`` when a ``LookupUpdateSpec`` is dispatched.
    For ``AIUpdateSpec``, the ``anthropic`` package must be installed
    (``pip install reconciler[ai]``); a ``NotImplementedError`` is raised
    when it is absent.
    """

    def __init__(
        self,
        reader: WorkbookReader | None = None,
        parser: TableParser | None = None,
    ) -> None:
        self._set_updater = SetValueUpdater()
        self._template_updater = TemplateUpdater()
        self._lookup_updater: LookupUpdater | None = (
            LookupUpdater(reader=reader, parser=parser)
            if reader is not None and parser is not None
            else None
        )

    def dispatch(self, table: Table, spec: UpdateSpec) -> tuple[Table, list[FixChange]]:
        if isinstance(spec, SetUpdateSpec):
            return self._set_updater.apply(table, spec)
        if isinstance(spec, TemplateUpdateSpec):
            return self._template_updater.apply(table, spec)
        if isinstance(spec, LookupUpdateSpec):
            if self._lookup_updater is None:
                raise ValueError(
                    "UpdaterDispatcher requires a reader and parser to dispatch "
                    "LookupUpdateSpec. Pass them via UpdaterDispatcher(reader=..., parser=...)."
                )
            return self._lookup_updater.apply(table, spec)
        if isinstance(spec, AIUpdateSpec):
            try:
                from reconciler.core.updater.ai import AIUpdater

                return AIUpdater().apply(table, spec)
            except ImportError as exc:
                raise NotImplementedError(
                    "AIUpdater requires 'anthropic'. Install with: pip install reconciler[ai]"
                ) from exc
        raise TypeError(f"Unsupported UpdateSpec type: {type(spec)}")
