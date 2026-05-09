# core/excel

## Propósito
Implementar leitura e escrita de arquivos XLSX, traduzindo entre o mundo pandas/openpyxl e as entidades de domínio.

## Responsabilidades
- `reader.py` — implementa `WorkbookReader`; lê XLSX e retorna `Workbook` com células brutas.
- `writer.py` — implementa `WorkbookWriter`; serializa `Workbook` para XLSX no caminho dado.

## Não-responsabilidades
- Detecção de tabelas/cabeçalhos → `core/parsers/`.
- Validação de dados → `core/validators/`.
- Nunca sobrescreve o arquivo original.

## API pública
- `ExcelReader` (implementa `WorkbookReader`)
- `ExcelWriter` (implementa `WorkbookWriter`)

## Padrões
- `writer.py` recusa sobrescrever sem `overwrite=True` explícito.
- Erros de arquivo viram exceções tipadas (`FileNotFoundError`, `InvalidFileError`).
- Não expõe objetos pandas ou openpyxl fora deste módulo.

## Dependências permitidas
`core/domain/*`, stdlib, `pandas`, `openpyxl`. Proibido: typer, rich, cli/*.

## Testes
`tests/unit/core/excel/`. Fixtures XLSX em `tests/fixtures/`. Cobertura mínima: 85%.
