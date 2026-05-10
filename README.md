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

### Docker (ambiente preferido)

```bash
# Build da imagem
docker compose build

# Shell interativo dentro do container
docker compose run --rm app bash

# Executar comandos direto
docker compose run --rm app uv run reconciler --help
```

> O volume `.:/app` é montado automaticamente — edições no host refletem no container em tempo real.

## Windows

Download the latest `reconciler-win64.zip` from the
[GitHub Releases page](https://github.com/nilloferreiira/reconceiler/releases).

Extract the zip, open a terminal in the extracted folder, and run
`reconciler.exe --help` to get started. Full step-by-step instructions
(including PATH setup and a first-launch latency note) are in `README-WIN.txt`
inside the zip.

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
