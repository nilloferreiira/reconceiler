# IMPLEMENTATION_PLAN.md — Reconciler

> Plano de execução em micro-PRs. **Cada item = 1 branch = 1 PR para `develop`.**
> Siga a ordem. Dependências marcadas explicitamente.
> Releia o `CLAUDE.md` raiz antes de começar cada PR.

---

## Convenções

- **Tamanho-alvo:** revisável em 10–15 min (~150–300 linhas modificadas, exceto fixtures).
- **TDD obrigatório.** Commits `test:` antes de `feat:`.
- **Worktree:** indicado quando a etapa é paralelizável com outra. Caso contrário, branch normal.
- **Critérios de aceitação** são bloqueantes. Se algum não passa, PR não merge.

---

## Fase 0 — Fundação (PRs 1–4)

### PR 1 — `chore/bootstrap-project`
**Objetivo:** estrutura mínima do repositório com `uv` funcionando.

**Escopo:**
- `pyproject.toml` com Python 3.12, dependências mínimas (`typer`, `rich`).
- `uv.lock` gerado.
- Estrutura de diretórios vazia conforme `CLAUDE.md` §3 (com `__init__.py`).
- `.gitignore` (Python, `.reconciler/`, `.venv/`, `__pycache__`, etc).
- `README.md` mínimo (uma seção: "como rodar").
- Branches `main` e `develop` criadas; este PR vai para `develop`.

**Testes:**
- Nenhum funcional. Apenas: `uv run python -c "import reconciler"` deve funcionar.

**Critérios:**
- [ ] `uv sync` funciona do zero.
- [ ] Estrutura completa de pastas existe (mesmo vazias).
- [ ] `CLAUDE.md` e `IMPLEMENTATION_PLAN.md` commitados.

**Depende de:** nada.

---

### PR 2 — `chore/docker-dev-environment`
**Objetivo:** container de desenvolvimento.

**Escopo:**
- `Dockerfile` (multi-stage: builder com `uv`, runtime slim).
- `docker-compose.yml` com volume montado em `/app` e shell interativo.
- `.dockerignore`.
- Documentar no README como subir.

**Testes:**
- `docker compose build` sem erro.
- `docker compose run --rm app uv run python -c "import reconciler"` retorna 0.

**Critérios:**
- [ ] Imagem builda em < 2 min em cache frio.
- [ ] Volume permite hot edit (mudança no host reflete no container).
- [ ] README atualizado.

**Depende de:** PR 1.

---

### PR 3 — `chore/quality-tooling`
**Objetivo:** ruff, mypy, pytest configurados.

**Escopo:**
- Configurar `ruff` em `pyproject.toml` (lint + format, regras razoáveis sem ser agressivo).
- Configurar `mypy --strict` apenas para `src/reconciler/core`.
- Configurar `pytest` com `pytest-cov` (target `core` ≥ 80%).
- Adicionar como dev-dependencies via `uv add --dev`.
- Script de conveniência no README ("comandos comuns").

**Testes:**
- Todos os comandos do `CLAUDE.md` §12 rodam sem erro num projeto vazio.

**Critérios:**
- [ ] `uv run ruff check .` retorna 0.
- [ ] `uv run mypy src/reconciler/core` retorna 0 (sem código ainda, mas não falha).
- [ ] `uv run pytest` retorna 0 (sem testes ainda).

**Depende de:** PR 1.

---

### PR 4 — `docs/mini-claude-md-stubs`
**Objetivo:** criar todos os mini-CLAUDE.md (vazios mas estruturados) seguindo o template.

**Escopo:**
- Um `CLAUDE.md` em cada subpasta listada no `CLAUDE.md` §3.
- Cada um seguindo o template do §9.
- Conteúdo: o que se sabe agora (responsabilidades planejadas). Será refinado conforme PRs avançam.

**Testes:**
- Nenhum.

**Critérios:**
- [ ] Todo diretório de código tem seu `CLAUDE.md`.
- [ ] Nenhum passa de 50 linhas.
- [ ] Sem duplicação de conteúdo do raiz.

**Depende de:** PR 1.

---

## Fase 1 — Domain & Session (PRs 5–8)

### PR 5 — `feat/domain-entities`
**Objetivo:** entidades e value objects do domínio.

**Escopo:**
- `core/domain/entities.py`: `Workbook`, `Sheet`, `Table`, `Column`, `Cell` (dataclasses imutáveis).
- `core/domain/value_objects.py`: `TableId`, `ColumnId`, `CellPosition`, `FileHash`.
- `core/domain/issues.py`: `Issue`, `IssueSeverity`, `IssueType`.
- Sem dependência externa, sem pandas. Apenas stdlib + `typing`.

**Testes (escreva primeiro):**
- Construção de cada entidade com dados válidos.
- Igualdade e hash.
- Imutabilidade (tentar mutar levanta erro).
- Validações de invariantes (ex: `TableId` não pode ser vazio).

**Critérios:**
- [ ] Cobertura 100% (são dataclasses, é fácil).
- [ ] mypy strict passa.
- [ ] Mini-CLAUDE.md de `domain/` atualizado com a lista de entidades.

**Depende de:** PR 1, 3.

---

### PR 6 — `feat/domain-protocols`
**Objetivo:** interfaces (Protocols) que `application/` vai usar.

**Escopo:**
- `core/domain/protocols.py`:
  - `WorkbookReader` (carrega XLSX → `Workbook`).
  - `WorkbookWriter` (exporta `Workbook` → XLSX).
  - `SessionStore` (persiste/recupera sessão).
  - `TableParser` (detecta tabelas em `Sheet`).
  - `Validator` (recebe `Table`, retorna `list[Issue]`).
  - `AutoFixer` (recebe `Table` + `list[Issue]`, retorna `Table` modificada + log).

**Testes:**
- Stubs implementando cada protocolo passam isinstance check.
- mypy strict não reclama.

**Critérios:**
- [ ] Apenas `Protocol` + `runtime_checkable` quando faz sentido.
- [ ] Zero implementação real.
- [ ] Mini-CLAUDE.md de `domain/` lista os protocolos.

**Depende de:** PR 5.

---

### PR 7 — `feat/session-store-fs`
**Objetivo:** implementação de `SessionStore` em filesystem (`.reconciler/`).

**Escopo:**
- `core/session/file_session_store.py` implementa `SessionStore`.
- Estrutura: `.reconciler/session.json` + `data/<table_id>.parquet`.
- Métodos: `save`, `load`, `clear`, `exists`.
- Adicionar `pyarrow` como dependência.

**Testes (escreva primeiro):**
- Save + load round-trip preserva dados.
- `clear` apaga `.reconciler/`.
- `exists` retorna boolean correto.
- `load` quando não existe levanta erro tipado (`SessionNotFoundError`).
- Usa `tmp_path` do pytest, não polui cwd.

**Critérios:**
- [ ] Cobertura ≥ 90%.
- [ ] Não usa cwd real em nenhum teste.
- [ ] Mini-CLAUDE.md de `session/` documenta formato do `session.json`.

**Depende de:** PR 5, 6.

---

### PR 8 — `feat/session-invalidation`
**Objetivo:** detecção de sessão stale via SHA-256.

**Escopo:**
- `core/session/hashing.py`: `compute_file_hash(path) -> FileHash`.
- Adicionar campo `source_hashes` ao `session.json`.
- Método `SessionStore.is_stale(current_files: dict[Path, FileHash]) -> bool`.
- Erros tipados: `StaleSessionError`.

**Testes:**
- Hash determinístico para mesmo arquivo.
- Mudança de byte → hash diferente → stale.
- Arquivo deletado → stale.
- Sessão inexistente → `SessionNotFoundError` (não `StaleSessionError`).

**Critérios:**
- [ ] Cobertura ≥ 90%.
- [ ] Performance: hash de arquivo de 50MB em < 1s (teste de fixture grande, marcado `@pytest.mark.slow`).

**Depende de:** PR 7.

---

## Fase 2 — Excel I/O (PRs 9–11)

### PR 9 — `feat/excel-reader`
**Objetivo:** implementar `WorkbookReader` (XLSX → entidades de domínio).

**Escopo:**
- `core/excel/reader.py` implementa `WorkbookReader`.
- Adicionar `pandas`, `openpyxl` como dependência.
- Lê todas as abas, retorna `Workbook` com `Sheet`s.
- **Não detecta tabelas ainda** — isso é trabalho do `TableParser` (PR 12). Aqui só lê células brutas.

**Testes (escreva primeiro):**
- Fixture: `tests/fixtures/simple_one_sheet.xlsx` (5 colunas × 10 linhas).
- Fixture: `tests/fixtures/multi_sheet.xlsx` (3 abas).
- Fixture: `tests/fixtures/empty.xlsx`.
- Caminho inválido → `FileNotFoundError`.
- Arquivo não-XLSX → erro tipado.

**Critérios:**
- [ ] Cobertura ≥ 85%.
- [ ] mypy strict passa.
- [ ] Fixtures commitadas com README explicando cada uma.

**Depende de:** PR 5, 6.

---

### PR 10 — `feat/excel-writer`
**Objetivo:** implementar `WorkbookWriter`.

**Escopo:**
- `core/excel/writer.py` implementa `WorkbookWriter`.
- Recebe `Workbook`, escreve XLSX no caminho dado.
- Recusa sobrescrever sem flag explícita (`overwrite=False` por default).

**Testes:**
- Round-trip: read → write → read produz dados idênticos.
- `overwrite=False` em path existente → erro.
- `overwrite=True` substitui.

**Critérios:**
- [ ] Cobertura ≥ 85%.

**Depende de:** PR 9.

---

### PR 11 — `feat/cli-skeleton-and-load`
**Objetivo:** CLI mínima funcional com `reconciler load`.

**Escopo:**
- `cli/main.py` com Typer app.
- `cli/commands/load.py`: comando `load <arquivo>`.
- Use case `LoadWorkbookUseCase` em `core/application/use_cases/load_workbook.py`.
- Wire-up: CLI → use case → reader + session store.
- Output com `rich`: tabela mostrando abas e dimensões.
- Registrar entry point no `pyproject.toml` (`reconciler = "reconciler.cli.main:app"`).

**Testes:**
- Use case (unit, com mocks): carrega e salva sessão.
- CLI (integração com `typer.testing.CliRunner`): `reconciler load fixture.xlsx` exit 0.
- Erro de arquivo inexistente: exit code ≠ 0, mensagem clara.

**Critérios:**
- [ ] Cobertura do use case ≥ 90%.
- [ ] Mini-CLAUDE.md de `application/` e `cli/` atualizados.
- [ ] **Marco:** primeira release jogável. Daqui pra frente, cada PR adiciona valor visível ao usuário.

**Depende de:** PR 7, 8, 9.

---

## Fase 3 — Parsers (PRs 12–13)

### PR 12 — `feat/header-detection`
**Objetivo:** detectar a linha de cabeçalho de uma `Sheet`.

**Escopo:**
- `core/parsers/header_detector.py`.
- Heurísticas: primeira linha não-vazia com células majoritariamente texto, sem numéricos puros, distinta da seguinte por tipo.
- Retorna índice da linha de cabeçalho ou `None`.

**Testes:**
- Cabeçalho na linha 0 (caso comum).
- Cabeçalho na linha 3 (com linhas de título acima).
- Sem cabeçalho claro → `None`.
- Cabeçalho com células vazias no meio.

**Critérios:**
- [ ] Cobertura ≥ 85%.
- [ ] Mini-CLAUDE.md descreve heurísticas usadas.

**Depende de:** PR 9.

---

### PR 13 — `feat/table-parser`
**Objetivo:** implementar `TableParser` — extrai `Table`s de uma `Sheet`.

**Escopo:**
- `core/parsers/table_parser.py` implementa `TableParser`.
- Usa `header_detector`. Define limites da tabela (até primeira linha totalmente vazia).
- Suporta múltiplas tabelas na mesma aba (separadas por linhas em branco).

**Testes:**
- Aba com 1 tabela bem comportada.
- Aba com 2 tabelas separadas.
- Aba sem tabela detectável → lista vazia.
- Tabela com colunas vazias no meio.

**Critérios:**
- [ ] Cobertura ≥ 85%.

**Depende de:** PR 12.

---

## Fase 4 — Validators (PRs 14–17, paralelizáveis com worktrees)

> PRs 14–17 são independentes entre si. Use worktrees se quiser tocar em paralelo. Todas dependem de PR 13.

### PR 14 — `feat/validator-empty-cells`
**Escopo:** `core/validators/empty_cells.py` implementa `Validator`. Detecta células vazias em colunas marcadas como obrigatórias (por enquanto, todas).

**Testes:** célula vazia, espaço em branco como vazio, `None` como vazio, célula preenchida ignorada.

**Critérios:** cobertura ≥ 90%, retorna `list[Issue]`, nunca lança.

---

### PR 15 — `feat/validator-duplicates`
**Escopo:** `core/validators/duplicates.py`. Detecta valores duplicados por coluna.

**Testes:** sem duplicatas, 2 duplicatas exatas, duplicatas case-insensitive (com flag), N-tuplas (mesma combinação em 2+ colunas).

**Critérios:** cobertura ≥ 90%.

---

### PR 16 — `feat/validator-text-inconsistencies`
**Escopo:** `core/validators/text_inconsistencies.py`. Detecta espaços extras (leading/trailing/duplos) e diferenças de capitalização entre valores que deveriam ser iguais.

**Testes:** `"  João"` vs `"João"`, `"joão"` vs `"João"`, sem inconsistência.

**Critérios:** cobertura ≥ 90%.

---

### PR 17 — `feat/matching-similarity`
**Escopo:** `core/matching/similarity.py` usando `rapidfuzz`. API: `find_similar(values, threshold)` retorna grupos de prováveis duplicatas semânticas. Validator que usa esse módulo: `core/validators/similarity.py`.

**Testes:** `"Maria Silva"` vs `"Maira Silva"` (typo), `"Pedro"` vs `"Paulo"` não agrupar, threshold ajustável.

**Critérios:** cobertura ≥ 85%, performance: 1000 strings em < 1s.

---

## Fase 5 — Validate command (PR 18)

### PR 18 — `feat/cli-validate-command`
**Objetivo:** CLI `reconciler validate`.

**Escopo:**
- Use case `ValidateUseCase` em `core/application/use_cases/validate.py`.
- Recebe lista de validators via construtor (DI).
- Carrega tabelas da sessão, roda validators, retorna `list[Issue]`.
- CLI: `cli/commands/validate.py` renderiza issues em tabela `rich`, agrupado por severidade.
- Verifica sessão stale antes de rodar.

**Testes:**
- Use case com validators mockados.
- Use case com sessão stale → `StaleSessionError`.
- CLI: exit code 0 se sem issues, 1 se issues encontradas (configurável com flag `--strict`).

**Critérios:**
- [ ] Cobertura do use case ≥ 90%.
- [ ] Output formatado e legível.

**Depende de:** PRs 14–17 (todos os validators).

---

## Fase 6 — Autofix (PRs 19–21)

### PR 19 — `feat/autofix-trim-whitespace`
**Escopo:** `core/autofix/trim_whitespace.py`. Remove espaços extras. Implementa `AutoFixer`. Retorna nova `Table` + log de mudanças (linha, coluna, antes, depois).

**Testes:** trim leading/trailing, colapsa duplos internos, ignora colunas não-texto.

**Critérios:** cobertura ≥ 90%, **não muta** input (imutabilidade).

---

### PR 20 — `feat/autofix-normalize-case`
**Escopo:** `core/autofix/normalize_case.py`. Aplica normalização (Title Case ou outro modo configurável) onde detectou inconsistência.

**Testes:** Title Case, lowercase, ignora valores que já estão consistentes.

**Critérios:** cobertura ≥ 90%.

---

### PR 21 — `feat/cli-autofix-command`
**Escopo:** Use case `AutoFixUseCase` + comando `reconciler autofix`. Aplica todos os autofixers, salva sessão atualizada, mostra log de mudanças.

**Testes:** integração end-to-end com fixture conhecida.

**Critérios:** cobertura do use case ≥ 90%. Sessão atualizada corretamente.

**Depende de:** PRs 19, 20.

---

## Fase 7 — Reports & Export (PRs 22–23)

### PR 22 — `feat/reports-generation`
**Escopo:** `core/reports/`. Gera relatório Markdown e/ou JSON resumindo issues e correções aplicadas. Use case `GenerateReportUseCase`.

**Testes:** snapshot test do markdown gerado para fixture conhecida.

**Critérios:** cobertura ≥ 85%.

---

### PR 23 — `feat/cli-export-command`
**Escopo:** Comando `reconciler export <caminho>`. Use case `ExportUseCase` que pega sessão atual e usa `WorkbookWriter`. Recusa sobrescrever sem `--force`.

**Testes:** export gera arquivo lível por `WorkbookReader` com dados corretos.

**Critérios:** cobertura do use case ≥ 90%. **Marco: MVP completo.**

**Depende de:** PR 21.

---

## Fase 8 — Polimento (PRs 24+)

Estes são opcionais ou sob demanda. Não bloqueiam o MVP.

### PR 24 — `feat/cli-status-command`
`reconciler status`: mostra estado da sessão (arquivos carregados, hash, idade, stale ou não).

### PR 25 — `feat/cli-clear-command`
`reconciler clear`: apaga `.reconciler/`.

### PR 26 — `docs/user-guide`
README expandido com exemplos reais e troubleshooting.

### PR 27 — `chore/integration-tests`
Suite de testes end-to-end percorrendo fluxo completo com fixtures grandes.

---

## Resumo visual de dependências

```
PR1 ──┬── PR2 (docker)
      ├── PR3 (tooling) ──┐
      └── PR4 (mini docs) │
                          ├── PR5 (entities) ── PR6 (protocols) ──┐
                          │                                       ├── PR7 (session) ── PR8 (invalidation)
                          │                                       │
                          │                  PR9 (reader) ────────┤
                          │                  PR10 (writer) ───────┤
                          │                                       │
                          │                  PR11 (CLI + load) ◄──┘
                          │                       │
                          │                  PR12 (header) ── PR13 (parser)
                          │                                        │
                          │                  ┌── PR14 (empty)      │
                          │                  ├── PR15 (dups)       │
                          │                  ├── PR16 (text)       │  paralelos
                          │                  └── PR17 (similarity) │  (worktrees)
                          │                       │                │
                          │                  PR18 (validate cmd) ──┘
                          │                       │
                          │                  PR19, PR20 (autofixers, paralelos)
                          │                       │
                          │                  PR21 (autofix cmd)
                          │                       │
                          │                  PR22 (reports), PR23 (export)
                          │                       │
                          │                  ── MVP COMPLETO ──
```

---

## Como você (agente) deve usar este plano

1. Pegue **a próxima PR não-concluída** em ordem (a menos que tenha sido instruído de outra etapa).
2. Releia o `CLAUDE.md` raiz.
3. Releia o `CLAUDE.md` dos diretórios envolvidos.
4. Crie a branch com prefixo correto.
5. **Escreva testes primeiro.**
6. Implemente.
7. Atualize mini-CLAUDE.md afetados.
8. Abra PR para `develop` com checklist preenchido.
9. **Pare.** Aguarde review humano.
