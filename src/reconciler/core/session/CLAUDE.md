# core/session

## Propósito
Persistir e recuperar o estado da sessão do Reconciler em `.reconciler/` no diretório de trabalho.

## Responsabilidades
- `file_session_store.py` — implementa `SessionStore`; salva/carrega `session.json` + parquet por tabela.
- `hashing.py` — calcula SHA-256 de arquivos para detecção de sessão stale.

## Não-responsabilidades
- Orquestração de quando usar sessão → `core/application/`.
- Renderização de erros de sessão → `cli/`.

## Formato do session.json
```json
{
  "version": "0.1.0",
  "created_at": "<ISO8601 UTC>",
  "source_paths": ["<abs path to xlsx>"],
  "source_hashes": {"<path>": "<sha256 hex>"},
  "sheets": [{"name": "<sheet name>", "parquet_file": "data/<name>.parquet"}]
}
```
Células armazenadas como parquet com colunas `row: int32`, `col: int32`, `value_json: string` (valor codificado em JSON para preservar tipo).

## API pública
- `FileSessionStore` (implementa `SessionStore`)
  - `get_metadata() -> dict[str, Any]` — retorna o conteúdo bruto do `session.json` como dicionário
- `SessionNotFoundError` — levantado quando `.reconciler/session.json` não existe
- `compute_file_hash(path: Path) -> FileHash` (PR 8)

## Padrões
- Estrutura no disco: `.reconciler/session.json` + `.reconciler/data/<table_id>.parquet`.
- `session.json` contém: arquivos carregados, hashes SHA-256, timestamp, versão.
- `load()` sem sessão existente → `SessionNotFoundError`.
- `is_stale()` com hash divergente → `StaleSessionError`.
- Nunca usa o `cwd` diretamente nos testes — recebe `base_path` no construtor.

## Dependências permitidas
`core/domain/*`, stdlib, `pyarrow`. Proibido: pandas em produção (apenas em testes se necessário), cli/*.

## Testes
`tests/unit/core/session/`. Usa `tmp_path` do pytest. Cobertura mínima: 90%.
