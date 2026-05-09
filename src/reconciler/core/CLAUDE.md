# core

## Propósito
Regras de negócio puras do Reconciler — sem dependência de CLI, web ou framework externo.

## Responsabilidades
- Conter todas as entidades, protocolos, use cases e implementações de infraestrutura.
- Ser reutilizável por qualquer interface (CLI, FastAPI, etc.) sem alteração.

## Não-responsabilidades
- Renderização de output → `cli/`.
- Entry points e wiring → `cli/main.py`.

## Subpastas
- `domain/` — entidades, value objects, protocolos
- `application/` — use cases (orquestração)
- `excel/` — leitura/escrita XLSX
- `parsers/` — detecção de estruturas tabulares
- `validators/` — regras de validação
- `autofix/` — correções automáticas
- `matching/` — similaridade textual
- `reports/` — geração de relatórios
- `session/` — persistência e invalidação de sessão

## Dependências permitidas
Subpastas importam apenas de `core/domain/` e stdlib (salvo exceções documentadas em cada mini-CLAUDE.md).

## Testes
`tests/unit/core/` e `tests/integration/`. Cobertura mínima: 80%.
