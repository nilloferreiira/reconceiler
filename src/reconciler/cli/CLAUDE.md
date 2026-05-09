# cli

## Propósito
Interface de linha de comando do Reconciler — camada fina que traduz input do usuário em chamadas a use cases.

## Responsabilidades
- `main.py` — Typer app com registro de todos os subcomandos.
- `commands/` — um arquivo por comando (`load.py`, `validate.py`, `autofix.py`, `export.py`, `status.py`, `clear.py`).

## Não-responsabilidades
- Lógica de negócio → `core/application/`.
- Acesso direto a pandas, openpyxl → proibido aqui.

## API pública
Entry point via `pyproject.toml`: `reconciler = "reconciler.cli.main:app"`.

## Padrões
- Cada comando instancia o use case com as implementações concretas e chama `execute()`.
- Output renderizado com `rich` (tabelas, cores, progresso).
- Exit code 0 = sucesso, 1 = issues encontradas (validate com --strict), 2 = erro.
- Nunca usa `print()` — usa `rich.console.Console`.

## Dependências permitidas
`core/application/*`, `core/domain/*`, typer, rich. Proibido: pandas, openpyxl.

## Testes
`tests/integration/` via `typer.testing.CliRunner`. Sem exigência de cobertura mínima.
