# core/application

## Propósito
Orquestrar os use cases do Reconciler — coordena domínio e infraestrutura sem conhecer detalhes de implementação.

## Responsabilidades
- `use_cases/` — um arquivo por use case (`load_workbook.py`, `validate.py`, `autofix.py`, `export.py`, `generate_report.py`).
- Receber implementações via construtor (injeção de dependência).
- Retornar dados; nunca renderizar output.

## Não-responsabilidades
- Implementações concretas de leitura/escrita → `core/excel/`.
- Lógica de validação → `core/validators/`.
- Renderização → `cli/`.

## API pública
Classes de use case em `use_cases/`: `LoadWorkbookUseCase`, `ValidateUseCase`, `AutoFixUseCase`, `ExportUseCase`, `GenerateReportUseCase`, `DescribeUseCase`.

## Padrões
- Cada use case tem um único método público (`execute(...)` ou nome descritivo).
- Dependências recebidas no `__init__` como protocolos de `core/domain/protocols.py`.
- Nunca instancia implementações diretamente.

## Dependências permitidas
`core/domain/*` e stdlib. Proibido: pandas, openpyxl, typer, rich.

## Testes
`tests/unit/core/application/`. Mocks para as dependências. Cobertura mínima: 90%.
