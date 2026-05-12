# CRISPY: Updater Feature

## Objective

Add `reconciler describe` and `reconciler update <mode>` commands so AI agents (or users) can read a spreadsheet's structure as JSON and apply declarative column updates — set, template-based, lookup join, or AI-powered — without writing custom scripts. Follows the existing Clean Architecture pattern: two new use cases, a new `core/updater/` module, and thin CLI adapters.

## Architecture / Stack

- **`core/domain/`** — frozen dataclasses for `UpdateSpec` variants, `DescribeResult` types, `Updater` protocol; `get_metadata()` on `SessionStore`
- **`core/application/use_cases/`** — `DescribeUseCase`, `UpdateUseCase` orchestrate domain without touching I/O
- **`core/updater/`** — concrete updater implementations (`SetValueUpdater`, `TemplateUpdater`, `LookupUpdater`, `AIUpdater`); `UpdaterDispatcher` routes at runtime
- **`cli/commands/`** — `describe.py` and `update.py` as thin Typer adapters
- **`openpyxl`** — already in deps; used by `LookupUpdater` via injectable `WorkbookReader`
- **`anthropic>=0.54`** — optional dep for `AIUpdater`; gated behind `reconciler[ai]`

---

## PR Decomposition

### PR-1: Add domain types, protocol extensions, and `get_metadata`

| Field | Value |
|---|---|
| Branch | `feature/updater-domain-types` |
| Base | `develop` |
| Estimated size | ~150 lines |
| Depends on | none |

**Objective:** Establish all shared domain contracts required by every subsequent PR — `UpdateSpec` variants, `DescribeResult` hierarchy, `Updater` protocol, and `SessionStore.get_metadata()`.

**Scope:**
- Includes: `update_specs.py`, `describe_types.py`, `Updater` protocol in `protocols.py`, `get_metadata()` in `FileSessionStore`
- Excludes: use cases, updater implementations, CLI commands

**Commit sequence (TDD order):**
1. `test(domain): add failing tests for UpdateSpec variants and DescribeResult frozen dataclasses`
2. `test(session): add failing test for FileSessionStore.get_metadata`
3. `feat(domain): add UpdateSpec variants, DescribeResult types, and Updater protocol`
4. `feat(session): implement SessionStore.get_metadata returning raw session JSON`

**Blocking acceptance criteria:**
- [ ] All new tests pass and fail for the right reason before implementation
- [ ] `SetUpdateSpec`, `LookupUpdateSpec`, `TemplateUpdateSpec`, `AIUpdateSpec` are frozen dataclasses
- [ ] `get_metadata()` raises `SessionNotFoundError` when no session exists
- [ ] Core coverage ≥ 80%
- [ ] `mypy --strict` and `ruff check` pass with no errors

---

### PR-2: Add DescribeUseCase

| Field | Value |
|---|---|
| Branch | `feature/describe-use-case` |
| Base | `develop` |
| Estimated size | ~150 lines |
| Depends on | PR-1 |

**Objective:** Implement `DescribeUseCase` — parses the loaded workbook, computes freshness by comparing file hashes, and returns a `DescribeResult` with per-table column metadata and capped sample values.

**Scope:**
- Includes: `src/reconciler/core/application/use_cases/describe.py`, unit tests
- Excludes: CLI wiring, `DescribeResult` types (PR-1)

**Commit sequence (TDD order):**
1. `test(application): add failing tests for DescribeUseCase — result shape, row count, sample cap, freshness`
2. `feat(application): implement DescribeUseCase with hash-based freshness check`

**Blocking acceptance criteria:**
- [ ] All new tests pass and fail for the right reason before implementation
- [ ] `status` is `"fresh"` when hashes match, `"stale"` when file is missing or hash differs
- [ ] `sample_values` is capped at 5, `None` values excluded
- [ ] Core coverage ≥ 80%
- [ ] `mypy --strict` and `ruff check` pass with no errors

---

### PR-3: Add `reconciler describe` CLI command

| Field | Value |
|---|---|
| Branch | `feature/describe-cli-command` |
| Base | `develop` |
| Estimated size | ~120 lines |
| Depends on | PR-2 |

**Objective:** Wire `DescribeUseCase` into a `describe` Typer command that prints clean JSON to stdout (errors to stderr), enabling agent consumption.

**Scope:**
- Includes: `src/reconciler/cli/commands/describe.py`, `main.py` registration, integration tests
- Excludes: update commands, use case logic (PR-2)

**Commit sequence (TDD order):**
1. `test(cli): add failing integration tests for describe command — exit codes, JSON shape, column names, sample cap`
2. `feat(cli): add describe command with JSON stdout and stderr error output`
3. `feat(cli): register describe command in main.py`

**Blocking acceptance criteria:**
- [ ] All new tests pass and fail for the right reason before implementation
- [ ] `reconciler describe` without a session exits with code 2
- [ ] Output is valid JSON with `tables` and `session` keys
- [ ] Errors go to stderr; stdout contains only JSON
- [ ] `ruff check` passes with no errors

---

### PR-4: Add core/updater/ — SetValueUpdater, TemplateUpdater, UpdateUseCase

| Field | Value |
|---|---|
| Branch | `feature/updater-core-module` |
| Base | `develop` |
| Estimated size | ~280 lines |
| Depends on | PR-1 |

**Objective:** Build the `core/updater/` package with the two simplest updaters, `UpdaterDispatcher` (partial — set + template only), and `UpdateUseCase` that orchestrates apply-and-save.

**Scope:**
- Includes: `core/updater/__init__.py`, `CLAUDE.md`, `set_value.py`, `template.py`, `dispatcher.py` (set + template routing only), `use_cases/update.py`, unit tests for all three
- Excludes: `LookupUpdater`, `AIUpdater`, CLI commands; dispatcher stubs for lookup/ai may import lazily but not be tested here

**Commit sequence (TDD order):**
1. `test(updater): add failing tests for SetValueUpdater — all-cells set, change emission, no-op, immutability, column-not-found`
2. `test(updater): add failing tests for TemplateUpdater — cross-column interpolation, missing key, int values, immutability`
3. `test(application): add failing tests for UpdateUseCase — result type, check_stale call, session save, change propagation`
4. `feat(updater): implement SetValueUpdater`
5. `feat(updater): implement TemplateUpdater with _SafeFormatMap`
6. `feat(updater): add UpdaterDispatcher routing set and template specs`
7. `feat(application): implement UpdateUseCase`

**Blocking acceptance criteria:**
- [ ] All new tests pass and fail for the right reason before implementation
- [ ] Updaters never mutate the input `Table`
- [ ] `UpdateUseCase.execute()` calls `check_stale()` before touching workbook data
- [ ] `session.save()` is called exactly once per `execute()` call
- [ ] Core coverage ≥ 80%
- [ ] `mypy --strict` and `ruff check` pass with no errors

---

### PR-5: Add LookupUpdater — cross-file join

| Field | Value |
|---|---|
| Branch | `feature/lookup-updater` |
| Base | `develop` |
| Estimated size | ~160 lines |
| Depends on | PR-4 |

**Objective:** Implement `LookupUpdater` with injectable `WorkbookReader` and `TableParser` that performs a keyed join against an external XLSX file; wire it into `UpdaterDispatcher`.

**Scope:**
- Includes: `core/updater/lookup.py`, dispatcher routing for `LookupUpdateSpec`, unit tests with mocked reader/parser
- Excludes: CLI commands, AI updater

**Commit sequence (TDD order):**
1. `test(updater): add failing tests for LookupUpdater — fill from lookup, custom template, missing key skips, immutability, missing lookup columns raises`
2. `feat(updater): implement LookupUpdater with injectable reader and parser`
3. `feat(updater): add LookupUpdateSpec routing in UpdaterDispatcher`

**Blocking acceptance criteria:**
- [ ] All new tests pass and fail for the right reason before implementation
- [ ] Rows without a matching join key are left unchanged, no `FixChange` emitted
- [ ] `ValueError` is raised when `match_on` or `take_value` columns are absent from the lookup file
- [ ] Custom `template` with `{lookup_value}` and `{current_value}` works correctly
- [ ] Core coverage ≥ 80%
- [ ] `mypy --strict` and `ruff check` pass with no errors

---

### PR-6: Add `reconciler update` CLI command group

| Field | Value |
|---|---|
| Branch | `feature/update-cli-commands` |
| Base | `develop` |
| Estimated size | ~200 lines |
| Depends on | PR-4, PR-5 |

**Objective:** Wire all updater use cases into a `update` Typer group with `set`, `template`, `lookup`, and `ai` subcommands; display a Rich table of changes or a no-op message.

**Scope:**
- Includes: `src/reconciler/cli/commands/update.py`, `main.py` registration, integration tests for all subcommands including error paths
- Excludes: `AIUpdater` implementation (PR-7); the `ai` subcommand dispatches to it but error-handling for missing `anthropic` is tested here

**Commit sequence (TDD order):**
1. `test(cli): add failing integration tests for update set — exit codes, change output, nonexistent column`
2. `test(cli): add failing integration tests for update template and lookup — exit zero, lookup file missing`
3. `test(cli): add failing integration tests for update ai without anthropic installed`
4. `test(cli): add failing test for update --help subcommand listing`
5. `feat(cli): implement update command group with set, template, lookup, ai subcommands`
6. `feat(cli): register update_app Typer group in main.py`

**Blocking acceptance criteria:**
- [ ] All new tests pass and fail for the right reason before implementation
- [ ] `update set` on a nonexistent column exits with code 2
- [ ] `update ai` without `anthropic` installed exits with code 2 and mentions `reconciler[ai]`
- [ ] `update --help` lists all four subcommands
- [ ] `ruff check` passes with no errors

---

### PR-7: Add AIUpdater with optional anthropic dependency

| Field | Value |
|---|---|
| Branch | `feature/ai-updater` |
| Base | `develop` |
| Estimated size | ~130 lines |
| Depends on | PR-4 |

**Objective:** Implement `AIUpdater` behind an optional `reconciler[ai]` extra that sends column values to Claude via the Anthropic SDK and replaces them with the model's JSON-array response.

**Scope:**
- Includes: `core/updater/ai.py`, `pyproject.toml` optional dep + mypy override, unit tests (skipped unless `anthropic` is installed)
- Excludes: CLI changes (already done in PR-6)

**Commit sequence (TDD order):**
1. `test(updater): add skippable tests for AIUpdater — API call, response mismatch raises ValueError`
2. `feat(updater): implement AIUpdater calling claude-sonnet-4-6 with JSON prompt`
3. `chore(deps): add optional anthropic>=0.54 dep and mypy override for reconciler.core.updater.ai`

**Blocking acceptance criteria:**
- [ ] Tests are skipped (not failed) when `anthropic` is not installed
- [ ] `ValueError` raised when API response length doesn't match input length, message contains "mismatch"
- [ ] Base install (`uv sync` without extras) still passes full test suite
- [ ] Core coverage ≥ 80% (AI tests count when anthropic is present)
- [ ] `mypy --strict` and `ruff check` pass with no errors

---

## Execution Rules

1. **Gitflow**: all work branches off `develop`; only `develop` merges into `main` at release.
2. **Conventional Commits**: `feat`, `fix`, `test`, `chore`, `docs`, `refactor` — with scope. Vague messages ("WIP", "fix", "ajustes") are forbidden.
3. **TDD is mandatory**: `test:` commits precede `feat:` commits. Tests must be red for the right reason before any implementation.
4. **Agent stop**: after opening each PR the agent stops and waits for explicit human approval before advancing to the next PR.
5. **Parallel candidates**: PR-2 and PR-4 both depend only on PR-1 and share no state — they may proceed in parallel using git worktrees. All other PRs must follow their declared dependency order.
