# core/autofix

## Propósito
Aplicar correções automáticas em `Table`s, retornando nova tabela imutável com log de mudanças.

## Responsabilidades
- `trim_whitespace.py` — remove espaços leading/trailing e duplos internos.
- `normalize_case.py` — normaliza capitalização (Title Case ou modo configurável).

## Não-responsabilidades
- Detecção de problemas → `core/validators/`.
- Orquestração → `core/application/use_cases/autofix.py`.
- Persistência → `core/session/`.

## API pública
- `TrimWhitespaceAutoFixer`
- `NormalizeCaseAutoFixer`

## Padrões
- Implementam `AutoFixer` de `core/domain/protocols.py`.
- **Nunca mutam** o input — retornam nova `Table` + log de mudanças.
- Log contém: linha, coluna, valor antes, valor depois.
- Ignoram colunas não-texto silenciosamente.

## Dependências permitidas
`core/domain/*` e stdlib. Proibido: pandas, openpyxl, cli/*.

## Testes
`tests/unit/core/autofix/`. Cobertura mínima: 90%.
