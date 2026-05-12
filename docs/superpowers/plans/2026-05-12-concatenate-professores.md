# Concatenate Name and Email Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Update `Professores.xlsx` to populate the `MatrÍcula (IES)` column with `{Nome*} - {E-mail*}` using the Reconciler CLI.

**Architecture:** Use the existing `reconciler update template` command which uses Python `str.format_map` for row-level transformations.

**Tech Stack:** Python 3.12, Typer, Docker.

---

### Task 1: Initialize Session

**Files:**
- Modify: `.reconciler/` (directory)

- [ ] **Step 1: Load the source file inside Docker**
Run: `docker compose run --rm app bash -c "uv run reconciler load Professores.xlsx"`
Expected: Output showing "1 sheet(s) loaded from Professores.xlsx" and a summary table.

- [ ] **Step 2: Verify the session state**
Run: `docker compose run --rm app bash -c "uv run reconciler status"`
Expected: Output showing "Session: fresh" and mapping to `Professores.xlsx`.

### Task 2: Apply Template Update

**Files:**
- Modify: `.reconciler/data/` (parquet files updated)

- [ ] **Step 1: Run the update template command**
Run:
```bash
docker compose run --rm app bash -c "uv run reconciler update template \
  --table Dados_table_0 \
  --column \"MatrÍcula (IES)\" \
  --template \"{Nome*} - {E-mail*}\""
```
Expected: A Rich table displaying the changes for 21 rows. Row indices should match the `describe` output.

### Task 3: Export and Verify

**Files:**
- Create: `professores_updated.xlsx`

- [ ] **Step 1: Export the session to XLSX**
Run: `docker compose run --rm app bash -c "uv run reconciler export professores_updated.xlsx"`
Expected: Output "✓ Exported Dados_table_0 to professores_updated.xlsx".

- [ ] **Step 2: Verify file existence**
Run: `ls -l professores_updated.xlsx`
Expected: File exists and has a non-zero size.

- [ ] **Step 3: Commit the action (optional/meta)**
Run: `git status` (verify no unexpected file changes other than the new XLSX if not ignored).
*Note: .xlsx is ignored by git per previous logs.*
