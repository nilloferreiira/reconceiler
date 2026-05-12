# CRISPY: Windows Distribution

## Objective

Package the Reconciler CLI as a self-contained `reconciler.exe` for Windows using PyInstaller, so that end-users and agent CLIs can run it without installing Python, uv, or Docker. The executable is distributed as `reconciler-win64.zip` via GitHub Releases, built and published automatically by a GitHub Actions workflow on every version tag.

## Architecture / Stack

- **PyInstaller ≥ 6.0** — bundles Python runtime and all dependencies into a single one-file `.exe`
- **`src/reconciler/__main__.py`** — entry point consumed by PyInstaller (`python -m reconciler`)
- **`reconciler.spec`** — reproducible build spec; collects hidden imports for pandas, openpyxl, pyarrow, rapidfuzz
- **GitHub Actions (`windows-latest`)** — builds, smoke-tests, zips, and uploads the artifact on `v*` tag push
- **`softprops/action-gh-release@v2`** — publishes the zip to GitHub Releases

> **TDD note:** This feature is packaging-only. The spec explicitly states no new unit tests are required. Verification is via smoke tests executed in CI (`reconciler.exe --help` and `reconciler.exe load <fixture>`). No `test:` commits appear in the sequences below.

---

## PR Decomposition

### PR-1: Add PyInstaller entry point and dev dependency

| Field | Value |
|---|---|
| Branch | `chore/pyinstaller-setup` |
| Base | `develop` |
| Estimated size | ~15 lines |
| Depends on | none |

**Objective:** Wire up the `__main__` entry point so PyInstaller has a concrete Python file to analyse, and register pyinstaller as a dev dependency.

**Scope:**
- Includes: `src/reconciler/__main__.py` (3 lines), `pyproject.toml` (add `pyinstaller>=6.0` to `[dependency-groups].dev`), `uv.lock` (updated lockfile)
- Excludes: the spec file, any CI workflow, any documentation changes

**Commit sequence (in order):**
1. `chore(dist): add __main__ entry point for PyInstaller`
2. `chore(dist): add pyinstaller to dev dependencies`

**Blocking acceptance criteria:**
- [ ] `uv run python -m reconciler --help` exits 0 and prints the Typer command list
- [ ] `uv sync --all-groups` resolves without errors
- [ ] `uv run ruff check .` passes with no errors
- [ ] `uv run mypy src/reconciler/core` passes with no errors

---

### PR-2: Add PyInstaller spec for reproducible one-file builds

| Field | Value |
|---|---|
| Branch | `chore/pyinstaller-spec` |
| Base | `develop` |
| Estimated size | ~50 lines |
| Depends on | PR-1 |

**Objective:** Provide a committed `reconciler.spec` that produces a self-contained one-file executable, with all hidden imports for pandas, openpyxl, pyarrow, and rapidfuzz collected automatically.

**Scope:**
- Includes: `reconciler.spec` (PyInstaller Analysis + EXE in one-file mode), `.gitignore` update to exclude `dist/` and `build/`
- Excludes: CI workflow, documentation, any change to Python source files

**Commit sequence (in order):**
1. `chore(dist): exclude pyinstaller build artifacts from git`
2. `chore(dist): add PyInstaller spec for one-file Windows build`

**Blocking acceptance criteria:**
- [ ] `uv run pyinstaller reconciler.spec` completes without errors on Linux (produces `dist/reconciler`)
- [ ] `./dist/reconciler --help` exits 0 and matches output of `uv run reconciler --help`
- [ ] `./dist/reconciler load tests/fixtures/simple_one_sheet.xlsx` exits 0
- [ ] `dist/` and `build/` are absent from `git status` output

---

### PR-3: Add Windows distribution documentation

| Field | Value |
|---|---|
| Branch | `docs/windows-distribution` |
| Base | `develop` |
| Estimated size | ~40 lines |
| Depends on | none |

**Objective:** Give Windows users and agents everything they need to know — a quick-start text file inside the zip and a Windows section in the main README.

**Scope:**
- Includes: `README-WIN.txt` (plain text, no Markdown — included in the zip), `README.md` (add `## Windows` section after `## Docker`)
- Excludes: any source or CI changes

**Commit sequence (in order):**
1. `docs(dist): add Windows quick-start README`
2. `docs: add Windows download section to README`

**Blocking acceptance criteria:**
- [ ] `README-WIN.txt` covers: extract, open terminal, run `reconciler.exe --help`, all six commands, PATH tip, first-run latency note
- [ ] `README.md` `## Windows` section links to GitHub Releases and references `README-WIN.txt`
- [ ] `uv run ruff check .` still passes (no accidental Python file touched)

---

### PR-4: Add GitHub Actions Windows release workflow

| Field | Value |
|---|---|
| Branch | `ci/windows-release-workflow` |
| Base | `develop` |
| Estimated size | ~50 lines |
| Depends on | PR-2, PR-3 |

**Objective:** Automate the full release pipeline: build `reconciler.exe` on `windows-latest`, run smoke tests, package the zip, and publish to GitHub Releases on every `v*` tag push.

**Scope:**
- Includes: `.github/workflows/release-windows.yml` with triggers (`push: tags: v*`, `workflow_dispatch`), steps: checkout → uv install → `uv sync --all-groups` → `pyinstaller reconciler.spec` → smoke tests → `Compress-Archive` → `softprops/action-gh-release@v2` (conditional on tag)
- Excludes: any Linux build, any MSI/installer, changes to any other workflow

**Commit sequence (in order):**
1. `ci: add GitHub Actions workflow for Windows release`

**Blocking acceptance criteria:**
- [ ] Workflow file passes YAML lint (`yamllint` or GitHub's built-in validator)
- [ ] `workflow_dispatch` trigger runs the build and both smoke tests without error on `windows-latest`
- [ ] On a `v*` tag push, `reconciler-win64.zip` appears in the GitHub Release with `reconciler.exe` and `README-WIN.txt` inside
- [ ] Workflow does NOT publish a release when triggered via `workflow_dispatch` (only on tag)
- [ ] Both smoke tests (`.\dist\reconciler.exe --help` and `.\dist\reconciler.exe load tests\fixtures\simple_one_sheet.xlsx`) exit 0

---

## Execution Rules

1. **Gitflow**: all work branches off `develop`; only `develop` merges into `main` at release.
2. **Conventional Commits**: `feat`, `fix`, `test`, `chore`, `docs`, `ci`, `refactor` — with scope. Vague messages ("WIP", "fix", "ajustes") are forbidden.
3. **TDD is mandatory for business logic**: this feature is packaging-only; smoke tests in CI serve as the verification layer in place of unit tests.
4. **Agent stop**: after opening each PR the agent stops and waits for explicit human approval before advancing to the next PR.
5. **Worktrees**: PR-1 and PR-3 have no shared state and can progress in parallel; PR-2 depends on PR-1; PR-4 depends on both PR-2 and PR-3.
