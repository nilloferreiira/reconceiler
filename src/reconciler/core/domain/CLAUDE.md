# core/domain

## Propósito
Definir as entidades, value objects, erros e protocolos que formam a linguagem ubíqua do Reconciler.

## Responsabilidades
- `entities.py` — `Workbook`, `Sheet`, `Table`, `Column`, `Cell` (dataclasses imutáveis).
- `value_objects.py` — `TableId`, `ColumnId`, `CellPosition`, `FileHash`.
- `issues.py` — `Issue`, `IssueSeverity`, `IssueType`.
- `protocols.py` — `WorkbookReader`, `WorkbookWriter`, `SessionStore`, `TableParser`, `Validator`, `AutoFixer`.

## Não-responsabilidades
- Implementações concretas → `core/{excel,session,validators,...}`.
- Orquestração → `core/application/`.

## API pública
Tudo exportado diretamente dos módulos acima; sem `__init__.py` re-exports por enquanto.

## Padrões
- Zero dependências externas — apenas stdlib e `typing`.
- Entidades são `@dataclass(frozen=True)`.
- Protocolos usam `typing.Protocol`; `@runtime_checkable` só quando necessário.

## Dependências permitidas
Apenas stdlib e `typing`. Proibido: pandas, openpyxl, typer, rich.

## Testes
`tests/unit/core/domain/`. Cobertura mínima: 100% (dataclasses são simples).
