# Updater Feature Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `reconciler describe` and `reconciler update <mode>` commands so AI agents (or users) can read a spreadsheet's structure as JSON and apply declarative column updates — no custom scripts needed.

**Architecture:** Two new use cases (`DescribeUseCase`, `UpdateUseCase`) follow the exact same Clean Architecture pattern as existing use cases. A new `core/updater/` module (sibling of `core/autofix/`) holds the concrete updater implementations. The `UpdaterDispatcher` routes to the right updater based on the `UpdateSpec` type at runtime.

**Tech Stack:** Python 3.12, Typer 0.12, Rich, openpyxl (already in deps), `anthropic>=0.54` (optional, only for AI mode). All existing tooling: pytest, ruff, mypy --strict, uv.

---

## Agent Workflow (what this enables)

```bash
reconciler load turmas.xlsx
reconciler describe                          # agent reads JSON to understand columns + sample data
reconciler update lookup \
  --target-column "Código da turma" \
  --lookup-file disciplinas.xlsx \
  --match-on "Código" \
  --take-value "Nome" \
  --join-column "Disciplina" \
  --template "{lookup_value} - {current_value}"
reconciler export turmas_updated.xlsx
```

---

## File Map

### New files
| Path | Purpose |
|---|---|
| `src/reconciler/core/domain/update_specs.py` | Frozen dataclasses for each update mode; `UpdateSpec` union type |
| `src/reconciler/core/domain/describe_types.py` | `DescribeResult`, `TableDescription`, `ColumnDescription`, `SessionDescription` |
| `src/reconciler/core/application/use_cases/describe.py` | `DescribeUseCase` |
| `src/reconciler/core/application/use_cases/update.py` | `UpdateUseCase`, `UpdateResult` |
| `src/reconciler/core/updater/__init__.py` | Empty, marks package |
| `src/reconciler/core/updater/CLAUDE.md` | Mini docs for the module |
| `src/reconciler/core/updater/dispatcher.py` | `UpdaterDispatcher` — routes spec type to concrete updater |
| `src/reconciler/core/updater/set_value.py` | `SetValueUpdater` |
| `src/reconciler/core/updater/template.py` | `TemplateUpdater`, `_SafeFormatMap` |
| `src/reconciler/core/updater/lookup.py` | `LookupUpdater` (reads external XLSX via injectable `WorkbookReader`) |
| `src/reconciler/core/updater/ai.py` | `AIUpdater` (optional dep — only imported when `anthropic` is installed) |
| `src/reconciler/cli/commands/describe.py` | `describe()` CLI command — JSON output |
| `src/reconciler/cli/commands/update.py` | `update_app` Typer group with `set`, `template`, `lookup`, `ai` subcommands |
| `tests/unit/core/domain/test_update_specs.py` | Domain spec types |
| `tests/unit/core/domain/test_describe_types.py` | DescribeResult types |
| `tests/unit/core/application/test_describe.py` | DescribeUseCase unit tests |
| `tests/unit/core/application/test_update.py` | UpdateUseCase unit tests |
| `tests/unit/core/updater/test_set_value.py` | SetValueUpdater |
| `tests/unit/core/updater/test_template.py` | TemplateUpdater |
| `tests/unit/core/updater/test_lookup.py` | LookupUpdater (mock reader) |
| `tests/unit/core/updater/test_ai.py` | AIUpdater (mocked, skipif not installed) |
| `tests/integration/test_describe_command.py` | CLI describe integration |
| `tests/integration/test_update_command.py` | CLI update integration |

### Modified files
| Path | Change |
|---|---|
| `src/reconciler/core/domain/protocols.py` | Add `Updater` protocol; add `get_metadata()` to `SessionStore` protocol |
| `src/reconciler/core/session/file_session_store.py` | Implement `get_metadata()` |
| `src/reconciler/cli/main.py` | Register `describe` command and `update_app` Typer group |
| `pyproject.toml` | Add `[project.optional-dependencies] ai = ["anthropic>=0.54"]`; add mypy override for `reconciler.core.updater.ai` |

---

## Task 1: Domain types — UpdateSpec variants + DescribeResult + protocol extensions

**Files:**
- Create: `src/reconciler/core/domain/update_specs.py`
- Create: `src/reconciler/core/domain/describe_types.py`
- Modify: `src/reconciler/core/domain/protocols.py`
- Modify: `src/reconciler/core/session/file_session_store.py`
- Create: `tests/unit/core/domain/test_update_specs.py`
- Create: `tests/unit/core/domain/test_describe_types.py`
- Create: `tests/unit/core/session/test_get_metadata.py`

- [ ] **Step 1: Write failing tests for domain types**

```python
# tests/unit/core/domain/test_update_specs.py
from __future__ import annotations

from reconciler.core.domain.update_specs import (
    AIUpdateSpec,
    LookupUpdateSpec,
    SetUpdateSpec,
    TemplateUpdateSpec,
)


def test_set_update_spec_is_frozen() -> None:
    spec = SetUpdateSpec(target_column="Status", value="Ativo")
    try:
        spec.value = "other"  # type: ignore[misc]
    except Exception:
        pass
    assert spec.value == "Ativo"


def test_lookup_spec_has_default_template() -> None:
    spec = LookupUpdateSpec(
        target_column="X",
        lookup_file="f.xlsx",
        match_on="Code",
        take_value="Name",
        join_column="Ref",
    )
    assert spec.template == "{lookup_value}"


def test_template_spec_stores_template() -> None:
    spec = TemplateUpdateSpec(target_column="X", template="{A} - {B}")
    assert spec.template == "{A} - {B}"


def test_ai_spec_stores_prompt() -> None:
    spec = AIUpdateSpec(target_column="Nome", prompt="normalize to title case")
    assert spec.prompt == "normalize to title case"
```

```python
# tests/unit/core/domain/test_describe_types.py
from __future__ import annotations

from reconciler.core.domain.describe_types import (
    ColumnDescription,
    DescribeResult,
    SessionDescription,
    TableDescription,
)


def test_column_description_stores_samples() -> None:
    col = ColumnDescription(name="Nome", sample_values=("Alice", "Bob"))
    assert col.name == "Nome"
    assert col.sample_values == ("Alice", "Bob")


def test_describe_result_is_frozen() -> None:
    session = SessionDescription(source_files=("f.xlsx",), created_at="2026-01-01", status="fresh")
    result = DescribeResult(session=session, tables=())
    try:
        result.tables = (TableDescription(id="t", sheet="s", row_count=0, columns=()),)  # type: ignore[misc]
    except Exception:
        pass
    assert result.tables == ()
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/unit/core/domain/test_update_specs.py tests/unit/core/domain/test_describe_types.py -v
```

Expected: `ModuleNotFoundError` — files don't exist yet.

- [ ] **Step 3: Create `update_specs.py`**

```python
# src/reconciler/core/domain/update_specs.py
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Union


@dataclass(frozen=True)
class LookupUpdateSpec:
    target_column: str
    lookup_file: str
    match_on: str
    take_value: str
    join_column: str
    template: str = field(default="{lookup_value}")


@dataclass(frozen=True)
class TemplateUpdateSpec:
    target_column: str
    template: str


@dataclass(frozen=True)
class SetUpdateSpec:
    target_column: str
    value: str


@dataclass(frozen=True)
class AIUpdateSpec:
    target_column: str
    prompt: str


UpdateSpec = Union[LookupUpdateSpec, TemplateUpdateSpec, SetUpdateSpec, AIUpdateSpec]
```

- [ ] **Step 4: Create `describe_types.py`**

```python
# src/reconciler/core/domain/describe_types.py
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ColumnDescription:
    name: str
    sample_values: tuple[str, ...]


@dataclass(frozen=True)
class TableDescription:
    id: str
    sheet: str
    row_count: int
    columns: tuple[ColumnDescription, ...]


@dataclass(frozen=True)
class SessionDescription:
    source_files: tuple[str, ...]
    created_at: str
    status: str


@dataclass(frozen=True)
class DescribeResult:
    session: SessionDescription
    tables: tuple[TableDescription, ...]
```

- [ ] **Step 5: Add `Updater` protocol and `get_metadata()` to `protocols.py`**

Open `src/reconciler/core/domain/protocols.py` and add the following at the end of the imports section and at the end of the file:

```python
# Add to imports at the top:
from reconciler.core.domain.update_specs import UpdateSpec

# Add after the AutoFixer protocol:
@runtime_checkable
class Updater(Protocol):
    def update(self, table: Table, spec: UpdateSpec) -> tuple[Table, list[FixChange]]: ...
```

Add `get_metadata()` to the `SessionStore` protocol body, after `get_source_paths`:

```python
    def get_metadata(self) -> dict[str, Any]: ...
```

- [ ] **Step 6: Write failing test for `get_metadata()`**

```python
# tests/unit/core/session/test_get_metadata.py
from __future__ import annotations

import json
from pathlib import Path

import pytest

from reconciler.core.session.exceptions import SessionNotFoundError
from reconciler.core.session.file_session_store import FileSessionStore


def test_get_metadata_raises_when_no_session(tmp_path: Path) -> None:
    store = FileSessionStore(base_path=tmp_path)
    with pytest.raises(SessionNotFoundError):
        store.get_metadata()


def test_get_metadata_returns_session_dict(tmp_path: Path) -> None:
    # Write a minimal session.json directly
    session_dir = tmp_path / ".reconciler"
    session_dir.mkdir()
    payload = {
        "version": "0.1.0",
        "created_at": "2026-05-12T10:00:00+00:00",
        "source_paths": [str(tmp_path / "test.xlsx")],
        "source_hashes": {},
        "sheets": [],
    }
    (session_dir / "session.json").write_text(json.dumps(payload), encoding="utf-8")
    store = FileSessionStore(base_path=tmp_path)
    meta = store.get_metadata()
    assert meta["version"] == "0.1.0"
    assert meta["created_at"] == "2026-05-12T10:00:00+00:00"
```

- [ ] **Step 7: Run test to verify it fails**

```bash
uv run pytest tests/unit/core/session/test_get_metadata.py -v
```

Expected: FAIL — `get_metadata` not defined.

- [ ] **Step 8: Implement `get_metadata()` in `FileSessionStore`**

Add this method to `FileSessionStore` (after `get_source_paths`):

```python
def get_metadata(self) -> dict[str, Any]:
    if not self.exists():
        raise SessionNotFoundError("No session found. Run 'reconciler load <file>' first.")
    return json.loads(self._session_file.read_text(encoding="utf-8"))
```

- [ ] **Step 9: Run all new tests to verify they pass**

```bash
uv run pytest tests/unit/core/domain/test_update_specs.py tests/unit/core/domain/test_describe_types.py tests/unit/core/session/test_get_metadata.py -v
```

Expected: all PASS.

- [ ] **Step 10: Type-check and lint**

```bash
uv run mypy src/reconciler/core
uv run ruff check . && uv run ruff format --check .
```

Expected: no errors.

- [ ] **Step 11: Commit**

```bash
git checkout -b feature/updater-domain-types
git add src/reconciler/core/domain/update_specs.py \
        src/reconciler/core/domain/describe_types.py \
        src/reconciler/core/domain/protocols.py \
        src/reconciler/core/session/file_session_store.py \
        tests/unit/core/domain/test_update_specs.py \
        tests/unit/core/domain/test_describe_types.py \
        tests/unit/core/session/test_get_metadata.py
git commit -m "feat(domain): add UpdateSpec variants, DescribeResult types, Updater protocol, SessionStore.get_metadata"
```

---

## Task 2: DescribeUseCase

**Files:**
- Create: `src/reconciler/core/application/use_cases/describe.py`
- Create: `tests/unit/core/application/test_describe.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/unit/core/application/test_describe.py
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from reconciler.core.application.use_cases.describe import DescribeUseCase
from reconciler.core.domain.describe_types import DescribeResult
from reconciler.core.domain.entities import Cell, Column, Sheet, Table, Workbook
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
from reconciler.core.session.exceptions import SessionNotFoundError


def _make_workbook() -> Workbook:
    cells = (
        Cell(CellPosition(0, 0), "Alice"),
        Cell(CellPosition(1, 0), "Bob"),
        Cell(CellPosition(2, 0), None),
    )
    col = Column(id=ColumnId("Name"), cells=cells)
    table = Table(id=TableId("Sheet1_table_0"), columns=(col,))
    _ = table
    raw = (Cell(CellPosition(0, 0), "Alice"),)
    return Workbook(sheets=(Sheet(name="Sheet1", raw_cells=raw),))


def _make_session(*, exists: bool = True, stale: bool = False) -> MagicMock:
    session = MagicMock()
    session.exists.return_value = exists
    session.load.return_value = _make_workbook()
    session.get_source_paths.return_value = [Path("/fake/data.xlsx")]
    session.get_metadata.return_value = {
        "created_at": "2026-05-12T10:00:00+00:00",
        "source_hashes": {
            "/fake/data.xlsx": "abc123" if not stale else "different_hash"
        },
    }
    return session


def _make_parser(workbook: Workbook) -> MagicMock:
    parser = MagicMock()
    col = Column(
        id=ColumnId("Name"),
        cells=(
            Cell(CellPosition(0, 0), "Alice"),
            Cell(CellPosition(1, 0), "Bob"),
            Cell(CellPosition(2, 0), None),
        ),
    )
    table = Table(id=TableId("Sheet1_table_0"), columns=(col,))
    parser.parse.return_value = [table]
    return parser


class TestDescribeUseCase:
    def test_raises_when_no_session(self) -> None:
        session = _make_session(exists=False)
        parser = MagicMock()
        uc = DescribeUseCase(session=session, parser=parser)
        with pytest.raises(SessionNotFoundError):
            uc.execute()

    def test_returns_describe_result(self) -> None:
        wb = _make_workbook()
        session = _make_session()
        parser = _make_parser(wb)
        uc = DescribeUseCase(session=session, parser=parser)
        result = uc.execute()
        assert isinstance(result, DescribeResult)

    def test_includes_table_id_and_sheet(self) -> None:
        wb = _make_workbook()
        session = _make_session()
        parser = _make_parser(wb)
        uc = DescribeUseCase(session=session, parser=parser)
        result = uc.execute()
        assert result.tables[0].id == "Sheet1_table_0"
        assert result.tables[0].sheet == "Sheet1"

    def test_row_count_matches_column_cells(self) -> None:
        wb = _make_workbook()
        session = _make_session()
        parser = _make_parser(wb)
        uc = DescribeUseCase(session=session, parser=parser)
        result = uc.execute()
        assert result.tables[0].row_count == 3

    def test_sample_values_excludes_none(self) -> None:
        wb = _make_workbook()
        session = _make_session()
        parser = _make_parser(wb)
        uc = DescribeUseCase(session=session, parser=parser)
        result = uc.execute()
        col = result.tables[0].columns[0]
        assert "None" not in col.sample_values
        assert "Alice" in col.sample_values

    def test_sample_values_capped_at_five(self) -> None:
        # Column with 10 non-None values — only 5 should appear
        cells = tuple(Cell(CellPosition(i, 0), f"val{i}") for i in range(10))
        col = Column(id=ColumnId("X"), cells=cells)
        table = Table(id=TableId("S_table_0"), columns=(col,))
        session = _make_session()
        parser = MagicMock()
        parser.parse.return_value = [table]
        uc = DescribeUseCase(session=session, parser=parser)
        result = uc.execute()
        assert len(result.tables[0].columns[0].sample_values) == 5

    def test_status_fresh_when_hashes_match(self, monkeypatch: pytest.MonkeyPatch) -> None:
        session = _make_session()
        # Patch compute_file_hash to return matching hash
        monkeypatch.setattr(
            "reconciler.core.application.use_cases.describe.compute_file_hash",
            lambda path: type("H", (), {"value": "abc123"})(),
        )
        uc = DescribeUseCase(session=session, parser=_make_parser(_make_workbook()))
        result = uc.execute()
        assert result.session.status == "fresh"

    def test_status_stale_when_file_missing(self, monkeypatch: pytest.MonkeyPatch) -> None:
        session = _make_session()
        session.get_source_paths.return_value = [Path("/nonexistent/file.xlsx")]
        uc = DescribeUseCase(session=session, parser=_make_parser(_make_workbook()))
        result = uc.execute()
        assert result.session.status == "stale"

    def test_session_created_at_in_result(self) -> None:
        wb = _make_workbook()
        session = _make_session()
        parser = _make_parser(wb)
        uc = DescribeUseCase(session=session, parser=parser)
        result = uc.execute()
        assert result.session.created_at == "2026-05-12T10:00:00+00:00"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/unit/core/application/test_describe.py -v
```

Expected: `ModuleNotFoundError` for `describe.py`.

- [ ] **Step 3: Implement `DescribeUseCase`**

```python
# src/reconciler/core/application/use_cases/describe.py
from __future__ import annotations

from pathlib import Path

from reconciler.core.domain.describe_types import (
    ColumnDescription,
    DescribeResult,
    SessionDescription,
    TableDescription,
)
from reconciler.core.domain.protocols import SessionStore, TableParser
from reconciler.core.session.exceptions import SessionNotFoundError
from reconciler.core.session.hashing import compute_file_hash

_SAMPLE_SIZE = 5


class DescribeUseCase:
    def __init__(self, session: SessionStore, parser: TableParser) -> None:
        self._session = session
        self._parser = parser

    def execute(self) -> DescribeResult:
        if not self._session.exists():
            raise SessionNotFoundError("No session found. Run 'reconciler load <file>' first.")

        metadata = self._session.get_metadata()
        workbook = self._session.load()
        source_paths = self._session.get_source_paths()

        status = self._compute_status(source_paths, metadata)

        table_descs: list[TableDescription] = []
        for sheet in workbook.sheets:
            tables = self._parser.parse(sheet)
            for table in tables:
                col_descs = tuple(
                    ColumnDescription(
                        name=col.id.value,
                        sample_values=tuple(
                            str(c.value)
                            for c in col.cells
                            if c.value is not None
                        )[:_SAMPLE_SIZE],
                    )
                    for col in table.columns
                )
                row_count = len(table.columns[0].cells) if table.columns else 0
                table_descs.append(
                    TableDescription(
                        id=table.id.value,
                        sheet=sheet.name,
                        row_count=row_count,
                        columns=col_descs,
                    )
                )

        session_desc = SessionDescription(
            source_files=tuple(str(p) for p in source_paths),
            created_at=metadata.get("created_at", "unknown"),
            status=status,
        )
        return DescribeResult(session=session_desc, tables=tuple(table_descs))

    def _compute_status(self, source_paths: list[Path], metadata: dict[str, object]) -> str:
        saved_hashes: dict[str, object] = metadata.get("source_hashes", {})  # type: ignore[assignment]
        for path in source_paths:
            if not path.exists():
                return "stale"
            current = compute_file_hash(path).value
            if saved_hashes.get(str(path)) != current:
                return "stale"
        return "fresh"
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/unit/core/application/test_describe.py -v
```

Expected: all PASS.

- [ ] **Step 5: Type-check and lint**

```bash
uv run mypy src/reconciler/core
uv run ruff check . && uv run ruff format --check .
```

- [ ] **Step 6: Commit**

```bash
git add src/reconciler/core/application/use_cases/describe.py \
        tests/unit/core/application/test_describe.py
git commit -m "feat(application): add DescribeUseCase"
```

---

## Task 3: `reconciler describe` CLI command

**Files:**
- Create: `src/reconciler/cli/commands/describe.py`
- Modify: `src/reconciler/cli/main.py`
- Create: `tests/integration/test_describe_command.py`

- [ ] **Step 1: Write failing integration tests**

```python
# tests/integration/test_describe_command.py
from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from reconciler.cli.main import app

FIXTURES = Path(__file__).parent.parent / "fixtures"
runner = CliRunner()


class TestDescribeCommand:
    def test_exits_two_without_session(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["describe"])
        assert result.exit_code == 2

    def test_exits_zero_after_load(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["describe"])
        assert result.exit_code == 0

    def test_output_is_valid_json(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["describe"])
        parsed = json.loads(result.output)
        assert isinstance(parsed, dict)

    def test_output_contains_tables_key(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["describe"])
        parsed = json.loads(result.output)
        assert "tables" in parsed
        assert len(parsed["tables"]) >= 1

    def test_output_contains_session_status(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["describe"])
        parsed = json.loads(result.output)
        assert "session" in parsed
        assert parsed["session"]["status"] in ("fresh", "stale")

    def test_sample_values_present_and_capped(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["describe"])
        parsed = json.loads(result.output)
        for table in parsed["tables"]:
            for col in table["columns"]:
                assert len(col["sample_values"]) <= 5

    def test_column_names_present(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(app, ["describe"])
        parsed = json.loads(result.output)
        col_names = [col["name"] for col in parsed["tables"][0]["columns"]]
        assert len(col_names) > 0
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/integration/test_describe_command.py -v
```

Expected: FAIL — `describe` command not registered.

- [ ] **Step 3: Create `describe.py` CLI command**

```python
# src/reconciler/cli/commands/describe.py
from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import typer
from rich.console import Console

from reconciler.core.application.use_cases.describe import DescribeUseCase
from reconciler.core.parsers.table_parser import ExcelTableParser
from reconciler.core.session.exceptions import SessionNotFoundError
from reconciler.core.session.file_session_store import FileSessionStore

console = Console(stderr=True)


def describe() -> None:
    """Output the current session structure as JSON for agent consumption."""
    session = FileSessionStore(base_path=Path.cwd())
    parser = ExcelTableParser()
    use_case = DescribeUseCase(session=session, parser=parser)

    try:
        result = use_case.execute()
    except SessionNotFoundError as exc:
        console.print(f"[bold red]Error:[/bold red] {exc}")
        raise typer.Exit(code=2) from exc

    print(json.dumps(dataclasses.asdict(result), indent=2, ensure_ascii=False))
```

Note: `Console(stderr=True)` sends error messages to stderr, keeping stdout clean JSON for agents. `print()` writes the JSON to stdout.

- [ ] **Step 4: Register in `main.py`**

Add to `src/reconciler/cli/main.py`:

```python
# Add import:
from reconciler.cli.commands.describe import describe

# Add after existing app.command registrations:
app.command("describe")(describe)
```

- [ ] **Step 5: Run integration tests**

```bash
uv run pytest tests/integration/test_describe_command.py -v
```

Expected: all PASS.

- [ ] **Step 6: Smoke test manually**

```bash
uv run reconciler load tests/fixtures/simple_one_sheet.xlsx
uv run reconciler describe
```

Expected: JSON printed to terminal with `tables`, `session`, `columns`, `sample_values`.

- [ ] **Step 7: Commit**

```bash
git add src/reconciler/cli/commands/describe.py \
        src/reconciler/cli/main.py \
        tests/integration/test_describe_command.py
git commit -m "feat(cli): add describe command — JSON session structure for agent consumption"
```

---

## Task 4: core/updater/ module — SetValueUpdater + TemplateUpdater + UpdateUseCase

**Files:**
- Create: `src/reconciler/core/updater/__init__.py`
- Create: `src/reconciler/core/updater/CLAUDE.md`
- Create: `src/reconciler/core/updater/set_value.py`
- Create: `src/reconciler/core/updater/template.py`
- Create: `src/reconciler/core/updater/dispatcher.py`
- Create: `src/reconciler/core/application/use_cases/update.py`
- Create: `tests/unit/core/updater/test_set_value.py`
- Create: `tests/unit/core/updater/test_template.py`
- Create: `tests/unit/core/application/test_update.py`

- [ ] **Step 1: Write failing tests for SetValueUpdater**

```python
# tests/unit/core/updater/test_set_value.py
from __future__ import annotations

import pytest

from reconciler.core.domain.entities import Cell, Column, Table
from reconciler.core.domain.update_specs import SetUpdateSpec
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
from reconciler.core.updater.set_value import SetValueUpdater


def _make_table(col_name: str, values: list[object]) -> Table:
    cells = tuple(Cell(CellPosition(i, 0), v) for i, v in enumerate(values))
    col = Column(id=ColumnId(col_name), cells=cells)
    return Table(id=TableId("T_table_0"), columns=(col,))


class TestSetValueUpdater:
    def test_sets_all_cells_to_value(self) -> None:
        table = _make_table("Status", ["A", "B", "C"])
        spec = SetUpdateSpec(target_column="Status", value="Ativo")
        new_table, _ = SetValueUpdater().update(table, spec)
        assert all(c.value == "Ativo" for c in new_table.columns[0].cells)

    def test_emits_fix_change_for_changed_cells(self) -> None:
        table = _make_table("Status", ["A", "Ativo"])
        spec = SetUpdateSpec(target_column="Status", value="Ativo")
        _, changes = SetValueUpdater().update(table, spec)
        assert len(changes) == 1
        assert changes[0].before == "A"
        assert changes[0].after == "Ativo"

    def test_no_change_when_value_already_matches(self) -> None:
        table = _make_table("Status", ["Ativo"])
        spec = SetUpdateSpec(target_column="Status", value="Ativo")
        _, changes = SetValueUpdater().update(table, spec)
        assert changes == []

    def test_handles_none_to_value_transition(self) -> None:
        table = _make_table("Status", [None])
        spec = SetUpdateSpec(target_column="Status", value="Ativo")
        new_table, changes = SetValueUpdater().update(table, spec)
        assert new_table.columns[0].cells[0].value == "Ativo"
        assert len(changes) == 1

    def test_does_not_touch_other_columns(self) -> None:
        cells_a = (Cell(CellPosition(0, 0), "old"),)
        cells_b = (Cell(CellPosition(0, 1), "keep"),)
        col_a = Column(id=ColumnId("A"), cells=cells_a)
        col_b = Column(id=ColumnId("B"), cells=cells_b)
        table = Table(id=TableId("T_table_0"), columns=(col_a, col_b))
        spec = SetUpdateSpec(target_column="A", value="new")
        new_table, _ = SetValueUpdater().update(table, spec)
        assert new_table.columns[1].cells[0].value == "keep"

    def test_does_not_mutate_input_table(self) -> None:
        table = _make_table("Status", ["A"])
        original_value = table.columns[0].cells[0].value
        spec = SetUpdateSpec(target_column="Status", value="Ativo")
        SetValueUpdater().update(table, spec)
        assert table.columns[0].cells[0].value == original_value

    def test_raises_when_column_not_found(self) -> None:
        table = _make_table("Status", ["A"])
        spec = SetUpdateSpec(target_column="Nonexistent", value="X")
        with pytest.raises(ValueError, match="Nonexistent"):
            SetValueUpdater().update(table, spec)
```

- [ ] **Step 2: Write failing tests for TemplateUpdater**

```python
# tests/unit/core/updater/test_template.py
from __future__ import annotations

from reconciler.core.domain.entities import Cell, Column, Table
from reconciler.core.domain.update_specs import TemplateUpdateSpec
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
from reconciler.core.updater.template import TemplateUpdater


def _make_two_col_table(
    col_a_values: list[object], col_b_values: list[object]
) -> Table:
    cells_a = tuple(Cell(CellPosition(i, 0), v) for i, v in enumerate(col_a_values))
    cells_b = tuple(Cell(CellPosition(i, 1), v) for i, v in enumerate(col_b_values))
    col_a = Column(id=ColumnId("A"), cells=cells_a)
    col_b = Column(id=ColumnId("B"), cells=cells_b)
    return Table(id=TableId("T_table_0"), columns=(col_a, col_b))


class TestTemplateUpdater:
    def test_applies_template_referencing_other_column(self) -> None:
        table = _make_two_col_table(["Direito", "None"], ["001", "002"])
        spec = TemplateUpdateSpec(target_column="B", template="{A} - {B}")
        new_table, _ = TemplateUpdater().update(table, spec)
        assert new_table.columns[1].cells[0].value == "Direito - 001"

    def test_missing_column_in_template_becomes_empty_string(self) -> None:
        table = _make_two_col_table(["X"], ["old"])
        spec = TemplateUpdateSpec(target_column="B", template="{Missing} - {B}")
        new_table, _ = TemplateUpdater().update(table, spec)
        assert new_table.columns[1].cells[0].value == " - old"

    def test_emits_fix_change_for_changed_cells(self) -> None:
        table = _make_two_col_table(["Direito"], ["001"])
        spec = TemplateUpdateSpec(target_column="B", template="{A} - {B}")
        _, changes = TemplateUpdater().update(table, spec)
        assert len(changes) == 1
        assert changes[0].before == "001"
        assert changes[0].after == "Direito - 001"

    def test_no_change_when_result_matches_current(self) -> None:
        table = _make_two_col_table(["Direito"], ["Direito - 001"])
        spec = TemplateUpdateSpec(target_column="B", template="{A} - {B}")
        _, changes = TemplateUpdater().update(table, spec)
        # "Direito - Direito - 001" != "Direito - 001", so there IS a change here
        # This test verifies no change when template output equals current value
        # To get no change: template = "{B}" (identity)
        table2 = _make_two_col_table(["unused"], ["exact"])
        spec2 = TemplateUpdateSpec(target_column="B", template="{B}")
        _, changes2 = TemplateUpdater().update(table2, spec2)
        assert changes2 == []

    def test_handles_int_values_in_referenced_columns(self) -> None:
        cells_a = (Cell(CellPosition(0, 0), 42),)
        cells_b = (Cell(CellPosition(0, 1), "old"),)
        col_a = Column(id=ColumnId("Num"), cells=cells_a)
        col_b = Column(id=ColumnId("Target"), cells=cells_b)
        table = Table(id=TableId("T_table_0"), columns=(col_a, col_b))
        spec = TemplateUpdateSpec(target_column="Target", template="{Num}-suffix")
        new_table, _ = TemplateUpdater().update(table, spec)
        assert new_table.columns[1].cells[0].value == "42-suffix"

    def test_does_not_mutate_input_table(self) -> None:
        table = _make_two_col_table(["X"], ["original"])
        spec = TemplateUpdateSpec(target_column="B", template="{A} - {B}")
        TemplateUpdater().update(table, spec)
        assert table.columns[1].cells[0].value == "original"
```

- [ ] **Step 3: Write failing tests for UpdateUseCase**

```python
# tests/unit/core/application/test_update.py
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from reconciler.core.application.use_cases.update import UpdateResult, UpdateUseCase
from reconciler.core.domain.entities import Cell, Column, Sheet, Table, Workbook
from reconciler.core.domain.protocols import FixChange
from reconciler.core.domain.update_specs import SetUpdateSpec
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
from reconciler.core.session.exceptions import SessionNotFoundError, StaleSessionError


def _make_workbook() -> Workbook:
    cells = (Cell(CellPosition(0, 0), "old"),)
    col = Column(id=ColumnId("Status"), cells=cells)
    Table(id=TableId("S_table_0"), columns=(col,))
    return Workbook(sheets=(Sheet(name="S", raw_cells=cells),))


class TestUpdateUseCase:
    def _setup(
        self,
        stale_error: Exception | None = None,
        changes: list[FixChange] | None = None,
    ) -> UpdateUseCase:
        session = MagicMock()
        session.load.return_value = _make_workbook()
        session.get_source_paths.return_value = []
        if stale_error:
            session.check_stale.side_effect = stale_error

        col = Column(id=ColumnId("Status"), cells=(Cell(CellPosition(0, 0), "old"),))
        table = Table(id=TableId("S_table_0"), columns=(col,))
        parser = MagicMock()
        parser.parse.return_value = [table]

        fixed_col = Column(id=ColumnId("Status"), cells=(Cell(CellPosition(0, 0), "Ativo"),))
        fixed_table = Table(id=TableId("S_table_0"), columns=(fixed_col,))
        updater = MagicMock()
        updater.update.return_value = (fixed_table, changes or [])

        return UpdateUseCase(session=session, parser=parser, updater=updater)

    def test_returns_update_result(self) -> None:
        uc = self._setup()
        result = uc.execute(SetUpdateSpec(target_column="Status", value="Ativo"))
        assert isinstance(result, UpdateResult)

    def test_calls_check_stale(self) -> None:
        session = MagicMock()
        session.load.return_value = _make_workbook()
        session.get_source_paths.return_value = []
        parser = MagicMock()
        parser.parse.return_value = []
        updater = MagicMock()
        uc = UpdateUseCase(session=session, parser=parser, updater=updater)
        uc.execute(SetUpdateSpec(target_column="X", value="Y"))
        session.check_stale.assert_called_once()

    def test_raises_session_not_found(self) -> None:
        uc = self._setup(stale_error=SessionNotFoundError("no session"))
        with pytest.raises(SessionNotFoundError):
            uc.execute(SetUpdateSpec(target_column="X", value="Y"))

    def test_raises_stale_session(self) -> None:
        uc = self._setup(stale_error=StaleSessionError("stale"))
        with pytest.raises(StaleSessionError):
            uc.execute(SetUpdateSpec(target_column="X", value="Y"))

    def test_changes_included_in_result(self) -> None:
        change = FixChange(
            table_id=TableId("S_table_0"),
            row_index=0,
            column_name="Status",
            before="old",
            after="Ativo",
        )
        uc = self._setup(changes=[change])
        result = uc.execute(SetUpdateSpec(target_column="Status", value="Ativo"))
        assert len(result.changes) == 1
        assert result.changes[0].after == "Ativo"

    def test_saves_updated_workbook_to_session(self) -> None:
        session = MagicMock()
        session.load.return_value = _make_workbook()
        source_paths = [MagicMock()]
        session.get_source_paths.return_value = source_paths
        col = Column(id=ColumnId("Status"), cells=(Cell(CellPosition(0, 0), "old"),))
        table = Table(id=TableId("S_table_0"), columns=(col,))
        parser = MagicMock()
        parser.parse.return_value = [table]
        fixed_col = Column(id=ColumnId("Status"), cells=(Cell(CellPosition(0, 0), "new"),))
        fixed_table = Table(id=TableId("S_table_0"), columns=(fixed_col,))
        updater = MagicMock()
        updater.update.return_value = (fixed_table, [])
        uc = UpdateUseCase(session=session, parser=parser, updater=updater)
        uc.execute(SetUpdateSpec(target_column="Status", value="new"))
        session.save.assert_called_once()
```

- [ ] **Step 4: Run tests to verify they fail**

```bash
uv run pytest tests/unit/core/updater/test_set_value.py tests/unit/core/updater/test_template.py tests/unit/core/application/test_update.py -v
```

Expected: `ModuleNotFoundError`.

- [ ] **Step 5: Create `core/updater/__init__.py`**

```python
# src/reconciler/core/updater/__init__.py
```

Empty file.

- [ ] **Step 6: Create `core/updater/CLAUDE.md`**

```markdown
# core/updater

## Propósito
Implementações que aplicam atualizações declarativas em Tables. Recebe um UpdateSpec e retorna uma nova Table com os valores alterados.

## Responsabilidades
- Implementar lógica de cada modo de atualização (set, template, lookup, ai).
- Retornar nova Table + list[FixChange] imutável.

## Não-responsabilidades
- Não orquestra execução → core/application/use_cases/update.py
- Não renderiza output → cli/
- Não valida dados → core/validators/

## API pública
- SetValueUpdater, TemplateUpdater, LookupUpdater, AIUpdater (opcional)
- UpdaterDispatcher — ponto de entrada único que delega ao updater correto

## Padrões
- Updaters nunca mutam a Table de entrada.
- Updaters recebem spec tipado específico; dispatcher faz o roteamento.
- AIUpdater apenas importável com dep opcional `reconciler[ai]`.

## Dependências permitidas
- core/domain/*, core/excel/ (apenas LookupUpdater), core/parsers/ (apenas LookupUpdater), stdlib.
- Proibido: typer, rich, cli/*, pandas (uso direto).

## Testes
tests/unit/core/updater/
```

- [ ] **Step 7: Create `set_value.py`**

```python
# src/reconciler/core/updater/set_value.py
from __future__ import annotations

from reconciler.core.domain.entities import Cell, Column, Table
from reconciler.core.domain.protocols import FixChange
from reconciler.core.domain.update_specs import SetUpdateSpec


class SetValueUpdater:
    def update(self, table: Table, spec: SetUpdateSpec) -> tuple[Table, list[FixChange]]:
        target = next(
            (col for col in table.columns if col.id.value == spec.target_column), None
        )
        if target is None:
            raise ValueError(
                f"Column '{spec.target_column}' not found in table '{table.id.value}'"
            )

        changes: list[FixChange] = []
        new_columns: list[Column] = []

        for col in table.columns:
            if col.id.value != spec.target_column:
                new_columns.append(col)
                continue

            new_cells: list[Cell] = []
            for cell in col.cells:
                if cell.value != spec.value:
                    changes.append(
                        FixChange(
                            table_id=table.id,
                            row_index=cell.position.row,
                            column_name=col.id.value,
                            before=cell.value,
                            after=spec.value,
                        )
                    )
                    new_cells.append(Cell(position=cell.position, value=spec.value))
                else:
                    new_cells.append(cell)
            new_columns.append(Column(id=col.id, cells=tuple(new_cells)))

        return Table(id=table.id, columns=tuple(new_columns)), changes
```

- [ ] **Step 8: Create `template.py`**

```python
# src/reconciler/core/updater/template.py
from __future__ import annotations

from reconciler.core.domain.entities import Cell, Column, Table
from reconciler.core.domain.protocols import FixChange
from reconciler.core.domain.update_specs import TemplateUpdateSpec


class _SafeFormatMap(dict):  # type: ignore[type-arg]
    def __missing__(self, key: str) -> str:
        return ""


class TemplateUpdater:
    def update(self, table: Table, spec: TemplateUpdateSpec) -> tuple[Table, list[FixChange]]:
        # Build {row_index: {col_name: str_value}} for all columns
        row_dicts: dict[int, dict[str, str]] = {}
        for col in table.columns:
            for cell in col.cells:
                row_dicts.setdefault(cell.position.row, {})[col.id.value] = (
                    str(cell.value) if cell.value is not None else ""
                )

        changes: list[FixChange] = []
        new_columns: list[Column] = []

        for col in table.columns:
            if col.id.value != spec.target_column:
                new_columns.append(col)
                continue

            new_cells: list[Cell] = []
            for cell in col.cells:
                row_dict = row_dicts.get(cell.position.row, {})
                new_value = spec.template.format_map(_SafeFormatMap(row_dict))
                current_str = str(cell.value) if cell.value is not None else ""
                if new_value != current_str:
                    changes.append(
                        FixChange(
                            table_id=table.id,
                            row_index=cell.position.row,
                            column_name=col.id.value,
                            before=cell.value,
                            after=new_value,
                        )
                    )
                    new_cells.append(Cell(position=cell.position, value=new_value))
                else:
                    new_cells.append(cell)
            new_columns.append(Column(id=col.id, cells=tuple(new_cells)))

        return Table(id=table.id, columns=tuple(new_columns)), changes
```

- [ ] **Step 9: Create partial `dispatcher.py`**

```python
# src/reconciler/core/updater/dispatcher.py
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
    def update(self, table: Table, spec: UpdateSpec) -> tuple[Table, list[FixChange]]:
        if isinstance(spec, SetUpdateSpec):
            return SetValueUpdater().update(table, spec)
        if isinstance(spec, TemplateUpdateSpec):
            return TemplateUpdater().update(table, spec)
        if isinstance(spec, LookupUpdateSpec):
            from reconciler.core.updater.lookup import LookupUpdater
            return LookupUpdater().update(table, spec)
        if isinstance(spec, AIUpdateSpec):
            return _get_ai_updater().update(table, spec)
        raise ValueError(f"Unknown UpdateSpec type: {type(spec)}")


def _get_ai_updater() -> object:
    try:
        from reconciler.core.updater.ai import AIUpdater
        return AIUpdater()
    except ImportError as exc:
        raise ImportError(
            "AI updater requires the 'ai' extra. Install with: uv pip install reconciler[ai]"
        ) from exc
```

- [ ] **Step 10: Create `UpdateUseCase`**

```python
# src/reconciler/core/application/use_cases/update.py
from __future__ import annotations

from dataclasses import dataclass, field

from reconciler.core.domain.entities import Cell, Sheet, Workbook
from reconciler.core.domain.protocols import FixChange, SessionStore, TableParser, Updater
from reconciler.core.domain.update_specs import UpdateSpec


@dataclass(frozen=True)
class UpdateResult:
    changes: list[FixChange] = field(default_factory=list)


class UpdateUseCase:
    def __init__(
        self,
        session: SessionStore,
        parser: TableParser,
        updater: Updater,
    ) -> None:
        self._session = session
        self._parser = parser
        self._updater = updater

    def execute(self, spec: UpdateSpec) -> UpdateResult:
        self._session.check_stale()
        source_paths = self._session.get_source_paths()
        workbook = self._session.load()

        all_changes: list[FixChange] = []
        new_sheets: list[Sheet] = []

        for sheet in workbook.sheets:
            tables = self._parser.parse(sheet)
            current_tables = list(tables)

            for idx, table in enumerate(tables):
                updated_table, changes = self._updater.update(table, spec)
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
```

- [ ] **Step 11: Run all tests**

```bash
uv run pytest tests/unit/core/updater/test_set_value.py tests/unit/core/updater/test_template.py tests/unit/core/application/test_update.py -v
```

Expected: all PASS.

- [ ] **Step 12: Type-check and lint**

```bash
uv run mypy src/reconciler/core
uv run ruff check . && uv run ruff format --check .
```

- [ ] **Step 13: Commit**

```bash
git add src/reconciler/core/updater/ \
        src/reconciler/core/application/use_cases/update.py \
        tests/unit/core/updater/test_set_value.py \
        tests/unit/core/updater/test_template.py \
        tests/unit/core/application/test_update.py
git commit -m "feat(updater): add core/updater/ module with SetValueUpdater, TemplateUpdater, UpdateUseCase"
```

---

## Task 5: LookupUpdater — cross-file join

**Files:**
- Create: `src/reconciler/core/updater/lookup.py`
- Create: `tests/unit/core/updater/test_lookup.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/unit/core/updater/test_lookup.py
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from reconciler.core.domain.entities import Cell, Column, Sheet, Table, Workbook
from reconciler.core.domain.update_specs import LookupUpdateSpec
from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
from reconciler.core.updater.lookup import LookupUpdater


def _make_main_table(join_values: list[object], target_values: list[object]) -> Table:
    join_cells = tuple(Cell(CellPosition(i, 0), v) for i, v in enumerate(join_values))
    target_cells = tuple(Cell(CellPosition(i, 1), v) for i, v in enumerate(target_values))
    col_join = Column(id=ColumnId("Disciplina"), cells=join_cells)
    col_target = Column(id=ColumnId("Código"), cells=target_cells)
    return Table(id=TableId("T_table_0"), columns=(col_join, col_target))


def _make_lookup_reader(codes: list[str], names: list[str]) -> MagicMock:
    """Build a mock WorkbookReader that returns a lookup workbook."""
    code_cells = tuple(Cell(CellPosition(i, 0), c) for i, c in enumerate(codes))
    name_cells = tuple(Cell(CellPosition(i, 1), n) for i, n in enumerate(names))
    col_code = Column(id=ColumnId("Código"), cells=code_cells)
    col_name = Column(id=ColumnId("Nome"), cells=name_cells)
    lookup_table = Table(id=TableId("L_table_0"), columns=(col_code, col_name))
    _ = lookup_table
    raw = code_cells
    sheet = Sheet(name="Dados", raw_cells=raw)
    wb = Workbook(sheets=(sheet,))

    reader = MagicMock()
    reader.read.return_value = wb
    return reader


def _make_parser(codes: list[str], names: list[str]) -> MagicMock:
    code_cells = tuple(Cell(CellPosition(i, 0), c) for i, c in enumerate(codes))
    name_cells = tuple(Cell(CellPosition(i, 1), n) for i, n in enumerate(names))
    col_code = Column(id=ColumnId("Código"), cells=code_cells)
    col_name = Column(id=ColumnId("Nome"), cells=name_cells)
    lookup_table = Table(id=TableId("L_table_0"), columns=(col_code, col_name))
    parser = MagicMock()
    parser.parse.return_value = [lookup_table]
    return parser


class TestLookupUpdater:
    def _make_updater(self, codes: list[str], names: list[str]) -> LookupUpdater:
        reader = _make_lookup_reader(codes, names)
        parser = _make_parser(codes, names)
        return LookupUpdater(reader=reader, parser=parser)

    def test_fills_target_column_from_lookup(self) -> None:
        table = _make_main_table(["245"], ["001"])
        spec = LookupUpdateSpec(
            target_column="Código",
            lookup_file="disc.xlsx",
            match_on="Código",
            take_value="Nome",
            join_column="Disciplina",
        )
        updater = self._make_updater(["245"], ["Direito Civil"])
        new_table, _ = updater.update(table, spec)
        assert new_table.columns[1].cells[0].value == "Direito Civil"

    def test_default_template_uses_lookup_value(self) -> None:
        table = _make_main_table(["245"], ["001"])
        spec = LookupUpdateSpec(
            target_column="Código",
            lookup_file="disc.xlsx",
            match_on="Código",
            take_value="Nome",
            join_column="Disciplina",
        )
        updater = self._make_updater(["245"], ["Direito Civil"])
        new_table, _ = updater.update(table, spec)
        assert new_table.columns[1].cells[0].value == "Direito Civil"

    def test_custom_template_combines_lookup_and_current(self) -> None:
        table = _make_main_table(["245"], ["1.003.01M"])
        spec = LookupUpdateSpec(
            target_column="Código",
            lookup_file="disc.xlsx",
            match_on="Código",
            take_value="Nome",
            join_column="Disciplina",
            template="{lookup_value} - {current_value}",
        )
        updater = self._make_updater(["245"], ["Direito Civil"])
        new_table, _ = updater.update(table, spec)
        assert new_table.columns[1].cells[0].value == "Direito Civil - 1.003.01M"

    def test_missing_join_key_skips_row(self) -> None:
        table = _make_main_table(["999"], ["old"])
        spec = LookupUpdateSpec(
            target_column="Código",
            lookup_file="disc.xlsx",
            match_on="Código",
            take_value="Nome",
            join_column="Disciplina",
        )
        updater = self._make_updater(["245"], ["Direito Civil"])
        new_table, changes = updater.update(table, spec)
        assert new_table.columns[1].cells[0].value == "old"
        assert changes == []

    def test_emits_fix_change_for_matched_row(self) -> None:
        table = _make_main_table(["245"], ["old"])
        spec = LookupUpdateSpec(
            target_column="Código",
            lookup_file="disc.xlsx",
            match_on="Código",
            take_value="Nome",
            join_column="Disciplina",
        )
        updater = self._make_updater(["245"], ["Direito Civil"])
        _, changes = updater.update(table, spec)
        assert len(changes) == 1
        assert changes[0].before == "old"
        assert changes[0].after == "Direito Civil"

    def test_does_not_mutate_input_table(self) -> None:
        table = _make_main_table(["245"], ["original"])
        spec = LookupUpdateSpec(
            target_column="Código",
            lookup_file="disc.xlsx",
            match_on="Código",
            take_value="Nome",
            join_column="Disciplina",
        )
        updater = self._make_updater(["245"], ["Direito Civil"])
        updater.update(table, spec)
        assert table.columns[1].cells[0].value == "original"

    def test_raises_when_lookup_columns_not_found(self) -> None:
        reader = _make_lookup_reader(["245"], ["Direito Civil"])
        parser = MagicMock()
        # Parser returns table without the expected columns
        col = Column(id=ColumnId("WrongCol"), cells=())
        parser.parse.return_value = [Table(id=TableId("L_table_0"), columns=(col,))]
        updater = LookupUpdater(reader=reader, parser=parser)
        table = _make_main_table(["245"], ["old"])
        spec = LookupUpdateSpec(
            target_column="Código",
            lookup_file="disc.xlsx",
            match_on="Código",
            take_value="Nome",
            join_column="Disciplina",
        )
        with pytest.raises(ValueError, match="Código"):
            updater.update(table, spec)
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/unit/core/updater/test_lookup.py -v
```

Expected: `ModuleNotFoundError`.

- [ ] **Step 3: Implement `LookupUpdater`**

```python
# src/reconciler/core/updater/lookup.py
from __future__ import annotations

from pathlib import Path

from reconciler.core.domain.entities import Cell, Column, Table
from reconciler.core.domain.protocols import FixChange, WorkbookReader
from reconciler.core.domain.update_specs import LookupUpdateSpec
from reconciler.core.parsers.table_parser import ExcelTableParser


class LookupUpdater:
    def __init__(
        self,
        reader: WorkbookReader | None = None,
        parser: object | None = None,
    ) -> None:
        if reader is None:
            from reconciler.core.excel.reader import ExcelReader
            reader = ExcelReader()
        self._reader = reader
        self._parser = parser or ExcelTableParser()

    def update(self, table: Table, spec: LookupUpdateSpec) -> tuple[Table, list[FixChange]]:
        lookup_map = self._build_lookup_map(spec)

        # Index join column and target column
        join_col = next(
            (c for c in table.columns if c.id.value == spec.join_column), None
        )
        target_col = next(
            (c for c in table.columns if c.id.value == spec.target_column), None
        )
        if join_col is None:
            raise ValueError(
                f"Join column '{spec.join_column}' not found in table '{table.id.value}'"
            )
        if target_col is None:
            raise ValueError(
                f"Target column '{spec.target_column}' not found in table '{table.id.value}'"
            )

        # Build {row_index: join_key}
        row_keys = {cell.position.row: str(cell.value) for cell in join_col.cells}

        changes: list[FixChange] = []
        new_columns: list[Column] = []

        for col in table.columns:
            if col.id.value != spec.target_column:
                new_columns.append(col)
                continue

            new_cells: list[Cell] = []
            for cell in col.cells:
                join_key = row_keys.get(cell.position.row)
                if join_key is None or join_key not in lookup_map:
                    new_cells.append(cell)
                    continue

                lookup_value = lookup_map[join_key]
                current_value = str(cell.value) if cell.value is not None else ""
                new_value = spec.template.format(
                    lookup_value=lookup_value, current_value=current_value
                )
                if new_value != current_value:
                    changes.append(
                        FixChange(
                            table_id=table.id,
                            row_index=cell.position.row,
                            column_name=col.id.value,
                            before=cell.value,
                            after=new_value,
                        )
                    )
                    new_cells.append(Cell(position=cell.position, value=new_value))
                else:
                    new_cells.append(cell)
            new_columns.append(Column(id=col.id, cells=tuple(new_cells)))

        return Table(id=table.id, columns=tuple(new_columns)), changes

    def _build_lookup_map(self, spec: LookupUpdateSpec) -> dict[str, str]:
        wb = self._reader.read(Path(spec.lookup_file))
        for sheet in wb.sheets:
            tables = self._parser.parse(sheet)  # type: ignore[attr-defined]
            for t in tables:
                match_col = next(
                    (c for c in t.columns if c.id.value == spec.match_on), None
                )
                value_col = next(
                    (c for c in t.columns if c.id.value == spec.take_value), None
                )
                if match_col is None or value_col is None:
                    continue
                return {
                    str(mk.value): str(vk.value) if vk.value is not None else ""
                    for mk, vk in zip(match_col.cells, value_col.cells)
                    if mk.value is not None
                }
        raise ValueError(
            f"Lookup file '{spec.lookup_file}' does not contain columns "
            f"'{spec.match_on}' and '{spec.take_value}'"
        )
```

- [ ] **Step 4: Run tests**

```bash
uv run pytest tests/unit/core/updater/test_lookup.py -v
```

Expected: all PASS.

- [ ] **Step 5: Type-check and lint**

```bash
uv run mypy src/reconciler/core
uv run ruff check . && uv run ruff format --check .
```

- [ ] **Step 6: Commit**

```bash
git add src/reconciler/core/updater/lookup.py tests/unit/core/updater/test_lookup.py
git commit -m "feat(updater): add LookupUpdater — cross-file join with injectable reader"
```

---

## Task 6: `reconciler update` CLI commands

**Files:**
- Create: `src/reconciler/cli/commands/update.py`
- Modify: `src/reconciler/cli/main.py`
- Create: `tests/integration/test_update_command.py`

- [ ] **Step 1: Write failing integration tests**

```python
# tests/integration/test_update_command.py
from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from reconciler.cli.main import app

FIXTURES = Path(__file__).parent.parent / "fixtures"
runner = CliRunner()


class TestUpdateSetCommand:
    def test_exits_two_without_session(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(
            app, ["update", "set", "--target-column", "Name", "--value", "X"]
        )
        assert result.exit_code == 2

    def test_exits_zero_after_load(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(
            app,
            ["update", "set", "--target-column", "Name", "--value", "TestValue"],
        )
        assert result.exit_code == 0

    def test_shows_changes_count(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(
            app,
            ["update", "set", "--target-column", "Name", "--value", "TestValue"],
        )
        # Either shows changes or "No changes applied"
        assert "change" in result.output.lower() or result.exit_code == 0

    def test_exits_two_for_nonexistent_column(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(
            app,
            ["update", "set", "--target-column", "DoesNotExist", "--value", "X"],
        )
        assert result.exit_code == 2


class TestUpdateTemplateCommand:
    def test_exits_zero_after_load(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(
            app,
            ["update", "template", "--target-column", "Name", "--template", "{Name}"],
        )
        assert result.exit_code == 0


class TestUpdateLookupCommand:
    def test_exits_two_without_lookup_file(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        result = runner.invoke(
            app,
            [
                "update", "lookup",
                "--target-column", "Name",
                "--lookup-file", str(tmp_path / "nonexistent.xlsx"),
                "--match-on", "Code",
                "--take-value", "Label",
                "--join-column", "Name",
            ],
        )
        assert result.exit_code == 2


class TestUpdateAICommand:
    def test_exits_two_without_anthropic_installed(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        runner.invoke(app, ["load", str(FIXTURES / "simple_one_sheet.xlsx")])
        # Simulate anthropic not installed
        import sys
        original = sys.modules.get("anthropic")
        sys.modules["anthropic"] = None  # type: ignore[assignment]
        try:
            result = runner.invoke(
                app,
                ["update", "ai", "--target-column", "Name", "--prompt", "normalize"],
            )
            assert result.exit_code == 2
            assert "ai" in result.output.lower() or "install" in result.output.lower()
        finally:
            if original is None:
                sys.modules.pop("anthropic", None)
            else:
                sys.modules["anthropic"] = original


class TestUpdateHelp:
    def test_update_help_shows_subcommands(self) -> None:
        result = runner.invoke(app, ["update", "--help"])
        assert result.exit_code == 0
        assert "set" in result.output
        assert "template" in result.output
        assert "lookup" in result.output
        assert "ai" in result.output
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/integration/test_update_command.py -v
```

Expected: FAIL — `update` subcommand not registered.

- [ ] **Step 3: Create `update.py` CLI command**

```python
# src/reconciler/cli/commands/update.py
from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table as RichTable

from reconciler.core.application.use_cases.update import UpdateUseCase
from reconciler.core.parsers.table_parser import ExcelTableParser
from reconciler.core.session.exceptions import SessionNotFoundError, StaleSessionError
from reconciler.core.session.file_session_store import FileSessionStore
from reconciler.core.updater.dispatcher import UpdaterDispatcher

console = Console()
update_app = typer.Typer(name="update", no_args_is_help=True)


@update_app.callback()
def _update_root() -> None:
    """Update a column in the loaded session using various strategies."""


def _run_update(spec: object) -> None:
    from reconciler.core.domain.update_specs import UpdateSpec
    session = FileSessionStore(base_path=Path.cwd())
    parser = ExcelTableParser()
    updater = UpdaterDispatcher()
    use_case = UpdateUseCase(session=session, parser=parser, updater=updater)

    try:
        result = use_case.execute(spec)  # type: ignore[arg-type]
    except SessionNotFoundError as exc:
        console.print(f"[bold red]Error:[/bold red] {exc}")
        raise typer.Exit(code=2) from exc
    except StaleSessionError as exc:
        console.print(f"[bold yellow]Warning:[/bold yellow] {exc}")
        raise typer.Exit(code=2) from exc
    except (ValueError, ImportError) as exc:
        console.print(f"[bold red]Error:[/bold red] {exc}")
        raise typer.Exit(code=2) from exc

    if not result.changes:
        console.print("[green]✓[/green] No changes applied.")
        return

    table = RichTable(title=f"Changes applied: {len(result.changes)}")
    table.add_column("Table")
    table.add_column("Column")
    table.add_column("Row", justify="right")
    table.add_column("Before")
    table.add_column("After")
    for change in result.changes:
        table.add_row(
            change.table_id.value,
            change.column_name,
            str(change.row_index),
            str(change.before),
            str(change.after),
        )
    console.print(table)


@update_app.command("set")
def update_set(
    target_column: str = typer.Option(..., "--target-column", help="Column to update"),
    value: str = typer.Option(..., "--value", help="Fixed value to write to all rows"),
) -> None:
    """Set all rows in a column to a fixed value."""
    from reconciler.core.domain.update_specs import SetUpdateSpec
    _run_update(SetUpdateSpec(target_column=target_column, value=value))


@update_app.command("template")
def update_template(
    target_column: str = typer.Option(..., "--target-column", help="Column to update"),
    template: str = typer.Option(
        ..., "--template", help="Template string, e.g. '{ColA} - {ColB}'"
    ),
) -> None:
    """Build column values from a template referencing other columns in the same row."""
    from reconciler.core.domain.update_specs import TemplateUpdateSpec
    _run_update(TemplateUpdateSpec(target_column=target_column, template=template))


@update_app.command("lookup")
def update_lookup(
    target_column: str = typer.Option(..., "--target-column", help="Column to update"),
    lookup_file: str = typer.Option(..., "--lookup-file", help="Path to lookup XLSX file"),
    match_on: str = typer.Option(..., "--match-on", help="Column in lookup file used as key"),
    take_value: str = typer.Option(
        ..., "--take-value", help="Column in lookup file whose value is pulled"
    ),
    join_column: str = typer.Option(
        ..., "--join-column", help="Column in main file that holds the join key"
    ),
    template: str = typer.Option(
        "{lookup_value}", "--template",
        help="Result template. Available: {lookup_value}, {current_value}"
    ),
) -> None:
    """Fill a column using values from another XLSX file (cross-file join)."""
    from reconciler.core.domain.update_specs import LookupUpdateSpec
    _run_update(
        LookupUpdateSpec(
            target_column=target_column,
            lookup_file=lookup_file,
            match_on=match_on,
            take_value=take_value,
            join_column=join_column,
            template=template,
        )
    )


@update_app.command("ai")
def update_ai(
    target_column: str = typer.Option(..., "--target-column", help="Column to update"),
    prompt: str = typer.Option(
        ..., "--prompt", help="Natural language transformation instruction"
    ),
) -> None:
    """Use Claude AI to transform values in the target column (requires reconciler[ai])."""
    from reconciler.core.domain.update_specs import AIUpdateSpec
    _run_update(AIUpdateSpec(target_column=target_column, prompt=prompt))
```

- [ ] **Step 4: Register in `main.py`**

Add to `src/reconciler/cli/main.py`:

```python
# Add import:
from reconciler.cli.commands.update import update_app

# Add after app.command("describe")(describe):
app.add_typer(update_app, name="update")
```

- [ ] **Step 5: Run integration tests**

```bash
uv run pytest tests/integration/test_update_command.py -v
```

Expected: all PASS (or skip AI test if anthropic manipulation is tricky — adjust as needed).

- [ ] **Step 6: Full test suite and coverage check**

```bash
uv run pytest --cov=src/reconciler/core --cov-report=term-missing
uv run ruff check . && uv run ruff format --check .
uv run mypy src/reconciler/core
```

Expected: coverage ≥ 80% on core, no type errors, no lint errors.

- [ ] **Step 7: Commit**

```bash
git add src/reconciler/cli/commands/update.py \
        src/reconciler/cli/main.py \
        tests/integration/test_update_command.py
git commit -m "feat(cli): add update command group with set, template, lookup, ai subcommands"
```

---

## Task 7: AIUpdater — optional AI-powered column transformation

> **Optional:** Base feature (Tasks 1–6) is complete without this. Implement when AI transformation is needed.

**Files:**
- Create: `src/reconciler/core/updater/ai.py`
- Modify: `pyproject.toml`
- Create: `tests/unit/core/updater/test_ai.py`

- [ ] **Step 1: Add optional dependency to `pyproject.toml`**

Add after `[project]` block:

```toml
[project.optional-dependencies]
ai = ["anthropic>=0.54"]
```

Add a mypy override so the file type-checks cleanly without anthropic installed:

```toml
[[tool.mypy.overrides]]
module = ["reconciler.core.updater.ai"]
ignore_missing_imports = true
```

- [ ] **Step 2: Write failing tests**

```python
# tests/unit/core/updater/test_ai.py
from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest

try:
    import anthropic as _anthropic
    _ANTHROPIC_AVAILABLE = True
except ImportError:
    _ANTHROPIC_AVAILABLE = False


def _make_table_with_col(values: list[str]) -> object:
    from reconciler.core.domain.entities import Cell, Column, Table
    from reconciler.core.domain.value_objects import CellPosition, ColumnId, TableId
    cells = tuple(Cell(CellPosition(i, 0), v) for i, v in enumerate(values))
    col = Column(id=ColumnId("Nome"), cells=cells)
    return Table(id=TableId("T_table_0"), columns=(col,))


@pytest.mark.skipif(not _ANTHROPIC_AVAILABLE, reason="anthropic not installed")
class TestAIUpdater:
    def test_calls_api_with_column_values(self) -> None:
        from reconciler.core.domain.update_specs import AIUpdateSpec
        from reconciler.core.updater.ai import AIUpdater

        table = _make_table_with_col(["alice", "bob"])
        spec = AIUpdateSpec(target_column="Nome", prompt="title case")

        mock_response = MagicMock()
        mock_response.content = [MagicMock(text=json.dumps(["Alice", "Bob"]))]

        with patch("reconciler.core.updater.ai.anthropic.Anthropic") as mock_client_cls:
            mock_client = MagicMock()
            mock_client_cls.return_value = mock_client
            mock_client.messages.create.return_value = mock_response
            updater = AIUpdater()
            new_table, changes = updater.update(table, spec)  # type: ignore[arg-type]

        assert new_table.columns[0].cells[0].value == "Alice"  # type: ignore[union-attr]
        assert new_table.columns[0].cells[1].value == "Bob"  # type: ignore[union-attr]
        assert len(changes) == 2

    def test_raises_on_response_length_mismatch(self) -> None:
        from reconciler.core.domain.update_specs import AIUpdateSpec
        from reconciler.core.updater.ai import AIUpdater

        table = _make_table_with_col(["alice", "bob"])
        spec = AIUpdateSpec(target_column="Nome", prompt="title case")

        mock_response = MagicMock()
        mock_response.content = [MagicMock(text=json.dumps(["Alice"]))]  # only 1 item

        with patch("reconciler.core.updater.ai.anthropic.Anthropic") as mock_client_cls:
            mock_client = MagicMock()
            mock_client_cls.return_value = mock_client
            mock_client.messages.create.return_value = mock_response
            updater = AIUpdater()
            with pytest.raises(ValueError, match="mismatch"):
                updater.update(table, spec)  # type: ignore[arg-type]
```

- [ ] **Step 3: Run tests to verify they fail**

```bash
uv run pytest tests/unit/core/updater/test_ai.py -v
```

Expected: tests skipped (anthropic not installed) or FAIL if installed.

- [ ] **Step 4: Create `ai.py`**

```python
# src/reconciler/core/updater/ai.py
# This module requires: pip install reconciler[ai]
from __future__ import annotations

import json

import anthropic

from reconciler.core.domain.entities import Cell, Column, Table
from reconciler.core.domain.protocols import FixChange
from reconciler.core.domain.update_specs import AIUpdateSpec

_SYSTEM_PROMPT = (
    "You are a data normalization assistant. Given a JSON list of values, apply the "
    "following transformation to each entry and return a JSON list of the same length "
    "with the transformed values. Return ONLY valid JSON — no markdown, no explanation."
)


class AIUpdater:
    def __init__(self, model: str = "claude-sonnet-4-6") -> None:
        self._client = anthropic.Anthropic()
        self._model = model

    def update(self, table: Table, spec: AIUpdateSpec) -> tuple[Table, list[FixChange]]:
        target_col = next(
            (c for c in table.columns if c.id.value == spec.target_column), None
        )
        if target_col is None:
            raise ValueError(
                f"Column '{spec.target_column}' not found in table '{table.id.value}'"
            )

        original_values = [
            str(cell.value) if cell.value is not None else "" for cell in target_col.cells
        ]
        transformed = self._call_api(spec.prompt, original_values)

        if len(transformed) != len(original_values):
            raise ValueError(
                f"API response length mismatch: sent {len(original_values)} values, "
                f"got {len(transformed)} back."
            )

        changes: list[FixChange] = []
        new_columns: list[Column] = []

        for col in table.columns:
            if col.id.value != spec.target_column:
                new_columns.append(col)
                continue

            new_cells: list[Cell] = []
            for idx, cell in enumerate(col.cells):
                new_value = transformed[idx]
                current_str = str(cell.value) if cell.value is not None else ""
                if new_value != current_str:
                    changes.append(
                        FixChange(
                            table_id=table.id,
                            row_index=cell.position.row,
                            column_name=col.id.value,
                            before=cell.value,
                            after=new_value,
                        )
                    )
                    new_cells.append(Cell(position=cell.position, value=new_value))
                else:
                    new_cells.append(cell)
            new_columns.append(Column(id=col.id, cells=tuple(new_cells)))

        return Table(id=table.id, columns=tuple(new_columns)), changes

    def _call_api(self, prompt: str, values: list[str]) -> list[str]:
        response = self._client.messages.create(
            model=self._model,
            max_tokens=4096,
            system=_SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": f'Transformation: "{prompt}"\nValues: {json.dumps(values, ensure_ascii=False)}',
                }
            ],
        )
        return json.loads(response.content[0].text)
```

- [ ] **Step 5: Install optional dep and run tests**

```bash
uv pip install "anthropic>=0.54"
uv run pytest tests/unit/core/updater/test_ai.py -v
```

Expected: tests run (not skipped) and PASS.

- [ ] **Step 6: Verify base install still works without anthropic**

```bash
uv pip uninstall anthropic
uv run reconciler update ai --target-column X --prompt Y
```

Expected: exit 2 with message mentioning `reconciler[ai]`.

- [ ] **Step 7: Run full test suite**

```bash
uv run pytest --cov=src/reconciler/core --cov-report=term-missing
uv run mypy src/reconciler/core
```

- [ ] **Step 8: Commit**

```bash
git add src/reconciler/core/updater/ai.py \
        pyproject.toml \
        tests/unit/core/updater/test_ai.py
git commit -m "feat(updater): add AIUpdater with optional anthropic dependency (reconciler[ai])"
```

---

## Verification (full feature)

After completing Tasks 1–6 (Tasks 7 is optional):

```bash
# All tests
uv run pytest

# Coverage — must be ≥ 80% on core
uv run pytest --cov=src/reconciler/core --cov-report=term-missing

# Type-check — must pass with --strict on core
uv run mypy src/reconciler/core

# Lint + format
uv run ruff check . && uv run ruff format --check .

# Manual smoke test — agent workflow
uv run reconciler load tests/fixtures/simple_one_sheet.xlsx
uv run reconciler describe                    # verify JSON output
uv run reconciler update set --target-column Name --value "TestValue"
uv run reconciler describe                    # verify sample_values changed
uv run reconciler export /tmp/out.xlsx
```

End-to-end with lookup (requires two xlsx files):

```bash
uv run reconciler load turmas.xlsx
uv run reconciler describe                   # agent reads column names + sample values
uv run reconciler update lookup \
  --target-column "Código da turma" \
  --lookup-file disciplinas.xlsx \
  --match-on "Código" \
  --take-value "Nome" \
  --join-column "Disciplina" \
  --template "{lookup_value} - {current_value}"
uv run reconciler export turmas_updated.xlsx
```
