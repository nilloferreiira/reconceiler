# tests

## Propósito
Suite de testes do Reconciler, organizada por tipo e seguindo TDD estrito.

## Responsabilidades
- `unit/` — testes de unidade isolados, sem I/O real (exceto `tmp_path`).
- `integration/` — testes de integração (CLI com `CliRunner`, fluxos end-to-end).
- `fixtures/` — arquivos XLSX de teste, nomeados pelo cenário.

## Padrões
- Fixtures XLSX: pequenas, nomeadas descritivamente (`empty_sheet.xlsx`, `duplicates_in_col_a.xlsx`).
- Cada fixture tem um `README.md` explicando seu conteúdo.
- Testes nunca dependem de ordem de execução.
- Nunca poluem o `cwd` real — usam `tmp_path`.
- `conftest.py` raiz: suprime exit code 5 enquanto a suite está vazia.
- Testes lentos marcados com `@pytest.mark.slow`.

## Estrutura esperada
```
tests/
├── conftest.py
├── unit/core/
│   ├── domain/
│   ├── application/
│   ├── excel/
│   ├── parsers/
│   ├── validators/
│   ├── autofix/
│   ├── matching/
│   ├── reports/
│   └── session/
├── integration/
└── fixtures/
```

## Cobertura mínima
Ver CLAUDE.md raiz §6 e mini-CLAUDE.md de cada módulo.
