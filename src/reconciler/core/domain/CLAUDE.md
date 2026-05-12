# core/domain

## Propósito
Definir as entidades, value objects, erros e protocolos que formam a linguagem ubíqua do Reconciler.

## Responsabilidades
- `entities.py` — `Workbook`, `Sheet`, `Table`, `Column`, `Cell` (dataclasses imutáveis).
- `value_objects.py` — `TableId`, `ColumnId`, `CellPosition`, `FileHash`.
- `issues.py` — `Issue`, `IssueSeverity`, `IssueType`.
- `protocols.py` — `WorkbookReader`, `WorkbookWriter`, `SessionStore`, `TableParser`, `Validator`, `AutoFixer`, `Updater`, `UpdateDispatcher`.
- `update_specs.py` — `SetUpdateSpec`, `TemplateUpdateSpec`, `LookupUpdateSpec`, `AIUpdateSpec`, `UpdateSpec`.
- `describe_types.py` — `ColumnInfo`, `TableInfo`, `SessionInfo`, `DescribeResult`.
- `exceptions.py` — `SessionNotFoundError`, `StaleSessionError`.

## Não-responsabilidades
- Implementações concretas → `core/{excel,session,validators,...}`.
- Orquestração → `core/application/`.

## API pública
- `entities.py`: `Workbook`, `Sheet`, `Table`, `Column`, `Cell`
- `value_objects.py`: `TableId`, `ColumnId`, `CellPosition`, `FileHash`
- `issues.py`: `Issue`, `IssueSeverity`, `IssueType`
- `protocols.py`: `WorkbookReader`, `WorkbookWriter`, `SessionStore`, `TableParser`, `Validator`, `AutoFixer`, `Updater`, `UpdateDispatcher`, `FixChange`
- `update_specs.py`: `SetUpdateSpec`, `TemplateUpdateSpec`, `LookupUpdateSpec`, `AIUpdateSpec`, `UpdateSpec`
- `describe_types.py`: `ColumnInfo`, `TableInfo`, `SessionInfo`, `DescribeResult`
- `exceptions.py`: `SessionNotFoundError`, `StaleSessionError`

## Padrões
- Zero dependências externas — apenas stdlib e `typing`.
- Entidades são `@dataclass(frozen=True)`.
- Protocolos usam `typing.Protocol`; `@runtime_checkable` só quando necessário.

## Dependências permitidas
Apenas stdlib e `typing`. Proibido: pandas, openpyxl, typer, rich.

## Testes
`tests/unit/core/domain/`. Cobertura mínima: 100% (dataclasses são simples).
