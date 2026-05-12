# Design Spec: Concatenate Name and Email in Professores.xlsx

## 1. Problem Statement
The user wants to populate the `MatrÍcula (IES)` column in the `Professores.xlsx` spreadsheet by concatenating the name and email of each professor in the format `{Nome*} - {E-mail*}`.

## 2. Approach: Template-Based Update
We will use the built-in `update template` command of the Reconciler CLI. This command allows computing new values for a column based on a Python string template that references other columns in the same row.

### 2.1 Table Identification
Based on previous exploration (`reconciler describe`), the target table is:
- **File:** `Professores.xlsx`
- **Table ID:** `Dados_table_0`
- **Columns involved:** `Nome*`, `E-mail*`, `MatrÍcula (IES)`

## 3. Execution Plan

1. **Load Phase**: Load `Professores.xlsx` to initialize a fresh session.
   ```bash
   uv run reconciler load Professores.xlsx
   ```

2. **Update Phase**: Execute the template update inside the Docker environment.
   ```bash
   uv run reconciler update template \
     --table Dados_table_0 \
     --column "MatrÍcula (IES)" \
     --template "{Nome*} - {E-mail*}"
   ```

3. **Export Phase**: Export the result to the requested filename.
   ```bash
   uv run reconciler export professores_updated.xlsx
   ```

## 4. Verification
- The `update` command output will display a table showing the `Before` (empty) and `After` (concatenated) values.
- We will verify the existence of `professores_updated.xlsx`.

## 5. Constraints & Edge Cases
- **Special Characters**: The column name `MatrÍcula (IES)` contains a non-ASCII character (`Í`). We must ensure proper encoding and quoting in the shell command.
- **Empty Values**: If either `Nome*` or `E-mail*` is empty, the template will still apply (e.g., `" - email"` or `"name - "`).
