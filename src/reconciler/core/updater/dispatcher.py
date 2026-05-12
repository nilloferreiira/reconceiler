from __future__ import annotations

from reconciler.core.domain.entities import Table
from reconciler.core.domain.protocols import FixChange
from reconciler.core.domain.update_specs import (
    AIUpdateSpec,
    LookupUpdateSpec,
    SetUpdateSpec,
    TemplateUpdateSpec,
    UpdateSpec,
)
from reconciler.core.updater.set_value import SetValueUpdater
from reconciler.core.updater.template import TemplateUpdater


class UpdaterDispatcher:
    """Route an ``UpdateSpec`` to the appropriate ``Updater`` implementation.

    Currently handles ``SetUpdateSpec`` and ``TemplateUpdateSpec``.
    ``LookupUpdateSpec`` and ``AIUpdateSpec`` raise ``NotImplementedError``
    and will be wired in PR-5 and PR-7 respectively.
    """

    def __init__(self) -> None:
        self._set_updater = SetValueUpdater()
        self._template_updater = TemplateUpdater()

    def dispatch(
        self, table: Table, spec: UpdateSpec
    ) -> tuple[Table, list[FixChange]]:
        if isinstance(spec, SetUpdateSpec):
            return self._set_updater.apply(table, spec)
        if isinstance(spec, TemplateUpdateSpec):
            return self._template_updater.apply(table, spec)
        if isinstance(spec, LookupUpdateSpec):
            raise NotImplementedError(
                "LookupUpdater is not yet implemented. It will be added in PR-5."
            )
        if isinstance(spec, AIUpdateSpec):
            raise NotImplementedError(
                "AIUpdater is not yet implemented. It will be added in PR-7."
            )
        raise TypeError(f"Unsupported UpdateSpec type: {type(spec)}")
