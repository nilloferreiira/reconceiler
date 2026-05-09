# core/matching

## Propósito
Calcular similaridade textual entre valores para detectar prováveis duplicatas semânticas.

## Responsabilidades
- `similarity.py` — `find_similar(values, threshold)` agrupa strings por similaridade usando `rapidfuzz`.

## Não-responsabilidades
- Classificar como `Issue` → `core/validators/similarity.py` faz o wrapping.
- Correção → `core/autofix/`.

## API pública
- `find_similar(values: list[str], threshold: float) -> list[list[str]]`

## Padrões
- API funcional pura — sem estado.
- Threshold padrão configurável; não hardcoded.
- Performance: 1000 strings em < 1s.

## Dependências permitidas
`core/domain/*`, stdlib, `rapidfuzz`. Proibido: pandas, openpyxl, cli/*.

## Testes
`tests/unit/core/matching/`. Cobertura mínima: 85%. Inclui teste de performance marcado `@pytest.mark.slow`.
