# core/updater

## Propósito
Aplicar atualizações em colunas de `Table`s conforme especificações (`UpdateSpec`), retornando nova tabela imutável com log de mudanças.

## Responsabilidades
- `set_value.py` — define `SetValueUpdater`: atribui valor fixo a todas as células de uma coluna.
- `template.py` — define `TemplateUpdater`: computa valores via `str.format_map` usando outras colunas como contexto.
- `lookup.py` — define `LookupUpdater`: join chaveado contra arquivo XLSX externo com `WorkbookReader` e `TableParser` injetáveis.
- `dispatcher.py` — define `UpdaterDispatcher`: roteia cada `UpdateSpec` para o `Updater` correto.

## Não-responsabilidades
- Orquestração e persistência → `core/application/use_cases/update.py`.
- Leitura/escrita de XLSX → `core/excel/`.
- Renderização de output → `cli/`.
- `AIUpdater` → PR-7.

## API pública
Exportado em `__init__.py`:
- `LookupUpdater`
- `SetValueUpdater`
- `TemplateUpdater`
- `UpdaterDispatcher`

## Padrões
- Updaters implementam o protocolo `Updater` de `core/domain/protocols.py`.
- **Nunca mutam** o input — retornam nova `Table` + `list[FixChange]`.
- `TemplateUpdater` usa `_SafeFormatMap`: chave ausente → célula inalterada, sem `FixChange`.
- `SetValueUpdater`, `TemplateUpdater` e `LookupUpdater` lançam `ValueError` se coluna alvo não existir.
- `LookupUpdater` lança `ValueError` se `match_on` ou `take_value` ausentes no arquivo de lookup.
- `UpdaterDispatcher(reader, parser)` — reader/parser opcionais; exigidos ao despachar `LookupUpdateSpec`.
- `UpdaterDispatcher.dispatch()` lança `NotImplementedError` apenas para `AIUpdateSpec`.

## Dependências permitidas
`core/domain/*` e stdlib. Proibido: pandas, openpyxl, typer, rich, cli/*.

## Testes
`tests/unit/core/updater/`. Cobertura mínima: 90%.
