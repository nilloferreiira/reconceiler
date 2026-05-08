# Reconciler

CLI tool to reconcile, validate, and correct data in XLSX spreadsheets.

## Como rodar

### Pré-requisitos

- Python 3.12+
- [`uv`](https://docs.astral.sh/uv/) (gerenciador de pacotes)

### Setup local

```bash
uv sync
```

### Executar a CLI

```bash
uv run reconciler --help
```

### Comandos disponíveis

```bash
uv run reconciler load <arquivo.xlsx>    # Carrega planilha e inicia sessão
uv run reconciler validate               # Valida os dados carregados
uv run reconciler autofix                # Aplica correções automáticas
uv run reconciler export <saida.xlsx>    # Exporta resultado
```

### Desenvolvimento

```bash
# Testes
uv run pytest
uv run pytest --cov=src/reconciler/core --cov-report=term-missing

# Qualidade de código
uv run ruff check .
uv run ruff format .
uv run mypy src/reconciler/core
```
