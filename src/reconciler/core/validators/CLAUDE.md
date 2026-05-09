# core/validators

## Propósito
Detectar problemas em `Table`s carregadas. Não corrigem nada — apenas descrevem o que está errado.

## Responsabilidades
- `empty_cells.py` — detecta células vazias em colunas obrigatórias.
- `duplicates.py` — detecta valores duplicados por coluna (exato e case-insensitive).
- `text_inconsistencies.py` — detecta espaços extras e diferenças de capitalização.
- `similarity.py` — detecta prováveis duplicatas semânticas via `rapidfuzz`.

## Não-responsabilidades
- Correção de dados → `core/autofix/`.
- Orquestração da execução → `core/application/use_cases/validate.py`.
- Renderização → `cli/`.

## API pública
- `EmptyCellsValidator`
- `DuplicatesValidator`
- `TextInconsistenciesValidator`
- `SimilarityValidator`

## Padrões
- Implementam `Validator` de `core/domain/protocols.py`.
- **Nunca lançam exceção** por dado inválido — erros viram `Issue`s.
- Stateless ou configuráveis via construtor.

## Dependências permitidas
`core/domain/*`, stdlib, `rapidfuzz` (apenas similarity). Proibido: pandas, openpyxl, cli/*.

## Testes
`tests/unit/core/validators/`. Cobertura mínima: 90%.
