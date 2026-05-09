# core/reports

## Propósito
Gerar relatórios resumindo issues encontradas e correções aplicadas, em Markdown e/ou JSON.

## Responsabilidades
- `generator.py` — lógica de renderização de relatório a partir de `list[Issue]` e log de autofix.

## Não-responsabilidades
- Orquestração → `core/application/use_cases/generate_report.py`.
- Escrita em disco → responsabilidade do use case ou CLI.
- Validação dos dados → `core/validators/`.

## API pública
- `ReportGenerator`

## Padrões
- Retorna string (Markdown) ou dict (JSON) — não escreve em disco.
- Testável via snapshot tests.

## Dependências permitidas
`core/domain/*` e stdlib. Proibido: pandas, openpyxl, cli/*.

## Testes
`tests/unit/core/reports/`. Snapshot tests do markdown gerado. Cobertura mínima: 85%.
