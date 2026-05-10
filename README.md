# Reconciler

CLI tool to validate and fix data in XLSX spreadsheets. Detects empty cells, duplicates, text inconsistencies, and similar values — then applies automatic corrections.

## How it works

1. **Load** a spreadsheet into a local session
2. **Validate** to find issues
3. **Autofix** to apply corrections automatically
4. **Export** the cleaned file

Session data is stored in `.reconciler/` in the directory where you run the commands.

## Setup

Requires Python 3.12+ and [`uv`](https://docs.astral.sh/uv/).

```bash
uv sync
```

## Usage

```bash
# Load a spreadsheet
uv run reconciler load data.xlsx

# See what's wrong
uv run reconciler validate

# Fix issues automatically
uv run reconciler autofix

# Export the result
uv run reconciler export cleaned.xlsx

# Other commands
uv run reconciler status       # Check session freshness
uv run reconciler clear        # Remove session data
```

## Docker

```bash
docker compose run --rm app bash
# then run commands normally inside the container
```

## Windows

Download the latest `reconciler-win64.zip` from the
[GitHub Releases page](https://github.com/nilloferreiira/reconceiler/releases).

Extract the zip, open a terminal in the extracted folder, and run
`reconciler.exe --help` to get started. Full step-by-step instructions
(including PATH setup and a first-launch latency note) are in `README-WIN.txt`
inside the zip.

## Development

```bash
uv run pytest                                                    # run tests
uv run pytest --cov=src/reconciler/core --cov-report=term-missing  # with coverage
uv run ruff check . && uv run ruff format .                      # lint + format
uv run mypy src/reconciler/core                                  # type check
```
