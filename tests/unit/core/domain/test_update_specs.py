"""Tests for UpdateSpec frozen dataclasses — written BEFORE implementation (TDD)."""

from pathlib import Path

import pytest

from reconciler.core.domain.update_specs import (
    AIUpdateSpec,
    LookupUpdateSpec,
    SetUpdateSpec,
    TemplateUpdateSpec,
)
from reconciler.core.domain.value_objects import TableId


class TestSetUpdateSpec:
    def test_construction(self) -> None:
        spec = SetUpdateSpec(table_id=TableId("t1"), column="status", value="active")
        assert spec.table_id == TableId("t1")
        assert spec.column == "status"
        assert spec.value == "active"

    def test_value_can_be_none(self) -> None:
        spec = SetUpdateSpec(table_id=TableId("t1"), column="col", value=None)
        assert spec.value is None

    def test_value_can_be_integer(self) -> None:
        spec = SetUpdateSpec(table_id=TableId("t1"), column="col", value=42)
        assert spec.value == 42

    def test_immutable(self) -> None:
        spec = SetUpdateSpec(table_id=TableId("t1"), column="col", value="x")
        with pytest.raises((AttributeError, TypeError)):
            spec.value = "y"  # type: ignore[misc]

    def test_equality(self) -> None:
        a = SetUpdateSpec(table_id=TableId("t1"), column="col", value="x")
        b = SetUpdateSpec(table_id=TableId("t1"), column="col", value="x")
        assert a == b

    def test_hashable(self) -> None:
        spec = SetUpdateSpec(table_id=TableId("t1"), column="col", value="x")
        assert len({spec, spec}) == 1


class TestTemplateUpdateSpec:
    def test_construction(self) -> None:
        spec = TemplateUpdateSpec(
            table_id=TableId("t1"),
            column="full_name",
            template="{first_name} {last_name}",
        )
        assert spec.table_id == TableId("t1")
        assert spec.column == "full_name"
        assert spec.template == "{first_name} {last_name}"

    def test_immutable(self) -> None:
        spec = TemplateUpdateSpec(table_id=TableId("t1"), column="col", template="{x}")
        with pytest.raises((AttributeError, TypeError)):
            spec.template = "{y}"  # type: ignore[misc]

    def test_equality(self) -> None:
        a = TemplateUpdateSpec(table_id=TableId("t1"), column="col", template="{x}")
        b = TemplateUpdateSpec(table_id=TableId("t1"), column="col", template="{x}")
        assert a == b

    def test_hashable(self) -> None:
        spec = TemplateUpdateSpec(table_id=TableId("t1"), column="col", template="{x}")
        assert len({spec, spec}) == 1


class TestLookupUpdateSpec:
    def test_construction_with_required_fields(self, tmp_path: Path) -> None:
        lookup_file = tmp_path / "lookup.xlsx"
        spec = LookupUpdateSpec(
            table_id=TableId("t1"),
            column="email",
            lookup_file=lookup_file,
            match_on="id",
            take_value="email_address",
        )
        assert spec.table_id == TableId("t1")
        assert spec.column == "email"
        assert spec.lookup_file == lookup_file
        assert spec.match_on == "id"
        assert spec.take_value == "email_address"

    def test_template_defaults_to_lookup_value(self, tmp_path: Path) -> None:
        spec = LookupUpdateSpec(
            table_id=TableId("t1"),
            column="col",
            lookup_file=tmp_path / "f.xlsx",
            match_on="id",
            take_value="val",
        )
        assert spec.template == "{lookup_value}"

    def test_template_can_be_overridden(self, tmp_path: Path) -> None:
        spec = LookupUpdateSpec(
            table_id=TableId("t1"),
            column="col",
            lookup_file=tmp_path / "f.xlsx",
            match_on="id",
            take_value="val",
            template="prefix_{lookup_value}",
        )
        assert spec.template == "prefix_{lookup_value}"

    def test_immutable(self, tmp_path: Path) -> None:
        spec = LookupUpdateSpec(
            table_id=TableId("t1"),
            column="col",
            lookup_file=tmp_path / "f.xlsx",
            match_on="id",
            take_value="val",
        )
        with pytest.raises((AttributeError, TypeError)):
            spec.match_on = "other"  # type: ignore[misc]

    def test_equality(self, tmp_path: Path) -> None:
        lf = tmp_path / "f.xlsx"
        a = LookupUpdateSpec(TableId("t1"), "col", lf, "id", "val")
        b = LookupUpdateSpec(TableId("t1"), "col", lf, "id", "val")
        assert a == b

    def test_hashable(self, tmp_path: Path) -> None:
        spec = LookupUpdateSpec(TableId("t1"), "col", tmp_path / "f.xlsx", "id", "val")
        assert len({spec, spec}) == 1


class TestAIUpdateSpec:
    def test_construction(self) -> None:
        spec = AIUpdateSpec(
            table_id=TableId("t1"),
            column="summary",
            prompt="Summarize the content of column 'description'.",
        )
        assert spec.table_id == TableId("t1")
        assert spec.column == "summary"
        assert spec.prompt == "Summarize the content of column 'description'."

    def test_immutable(self) -> None:
        spec = AIUpdateSpec(table_id=TableId("t1"), column="col", prompt="Do something")
        with pytest.raises((AttributeError, TypeError)):
            spec.prompt = "Do another thing"  # type: ignore[misc]

    def test_equality(self) -> None:
        a = AIUpdateSpec(table_id=TableId("t1"), column="col", prompt="p")
        b = AIUpdateSpec(table_id=TableId("t1"), column="col", prompt="p")
        assert a == b

    def test_hashable(self) -> None:
        spec = AIUpdateSpec(table_id=TableId("t1"), column="col", prompt="p")
        assert len({spec, spec}) == 1
