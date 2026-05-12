# core/updater

## Propósito
Aplicar atualizações em colunas de `Table`s conforme especificações (`UpdateSpec`), retornando nova tabela imutável com log de mudanças.

## Responsabilidades
- `set_value.py` — define `SetValueUpdater`: atribui valor fixo a todas as células de uma coluna.
- `template.py` — define `TemplateUpdater`: computa valores via `str.format_map` usando outras colunas como contexto.
- `dispatcher.py` — define `UpdaterDispatcher`: roteia cada `UpdateSpec` para o `Updater` correto.

## Não-responsabilidades
- Orquestração e persistência → `core/application/use_cases/update.py`.
- Leitura/escrita de XLSX → `core/excel/`.
- Renderização de output → `cli/`.
- `LookupUpdater` → PR-5. `AIUpdater` → PR-7.

## API pública
Exportado em `__init__.py`:
- `SetValueUpdater`
- `TemplateUpdater`
- `UpdaterDispatcher`

## Padrões
- Updaters implementam o protocolo `Updater` de `core/domain/protocols.py`.
- **Nunca mutam** o input — retornam nova `Table` + `list[FixChange]`.
- `TemplateUpdater` usa `_SafeFormatMap`: chave ausente → célula inalterada, sem `FixChange`.
- `SetValueUpdater` e `TemplateUpdater` lançam `ValueError` se a coluna alvo não existir.
- `UpdaterDispatcher.dispatch()` lança `NotImplementedError` para `LookupUpdateSpec` e `AIUpdateSpec`.

## Dependências permitidas
`core/domain/*` e stdlib. Proibido: pandas, openpyxl, typer, rich, cli/*.

## Testes
`tests/unit/core/updater/`. Cobertura mínima: 90%.
