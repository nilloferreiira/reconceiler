# CLAUDE.md — Reconciler

> Este arquivo é o contrato entre você (agente) e o repositório.
> Leia **inteiro** antes de qualquer mudança. Releia ao iniciar cada nova tarefa.

---

## 1. Contexto do projeto

**Reconciler** é uma ferramenta CLI em Python para reconciliar, validar e corrigir dados em planilhas XLSX. Carrega uma ou múltiplas planilhas, identifica estruturas tabulares, executa validações (campos vazios, duplicidades, similaridade textual, capitalização, espaços extras), aplica correções automáticas em lote e exporta o resultado.

**Foco da Fase 1 (atual):** CLI local, produtividade, automação e arquitetura desacoplada que permita reuso futuro em web (FastAPI + Next.js) sem reescrita do core.

**Princípio central:** toda regra de negócio vive no `core/`. A CLI é apenas uma interface fina sobre os use cases. O core não importa nada de `cli/`.

---

## 2. Stack

| Camada | Ferramenta | Motivo |
|---|---|---|
| Linguagem | Python 3.12 | Tipagem moderna, performance |
| Gerenciador de pacotes | `uv` | Rápido, lockfile determinístico |
| Manipulação XLSX | `pandas`, `openpyxl` | Padrão de mercado |
| Similaridade textual | `rapidfuzz` | Performance superior ao fuzzywuzzy |
| Persistência de sessão | `pyarrow` (parquet) | Eficiente para DataFrames |
| CLI | `typer`, `rich` | Tipagem nativa + UI bonita |
| Testes | `pytest`, `pytest-cov` | Padrão |
| Lint/Format | `ruff` | Substitui black/isort/flake8 |
| Tipos | `mypy --strict` | Apenas em `core/` |
| Container | Docker + docker-compose | Dev isolado |

**Não introduza novas dependências sem justificar no PR.**

---

## 3. Estrutura de diretórios

```
reconciler/
├── CLAUDE.md                    ← este arquivo
├── IMPLEMENTATION_PLAN.md       ← plano de PRs, leia antes de cada tarefa
├── pyproject.toml
├── uv.lock
├── Dockerfile
├── docker-compose.yml
├── README.md
│
├── src/reconciler/
│   ├── __init__.py
│   │
│   ├── core/                    ← regras de negócio puras
│   │   ├── CLAUDE.md
│   │   ├── domain/              ← entidades, value objects, protocolos
│   │   │   └── CLAUDE.md
│   │   ├── application/         ← use cases (orquestração)
│   │   │   └── CLAUDE.md
│   │   ├── excel/               ← leitura/escrita XLSX
│   │   │   └── CLAUDE.md
│   │   ├── parsers/             ← detecção de cabeçalhos e estruturas
│   │   │   └── CLAUDE.md
│   │   ├── validators/          ← regras de validação
│   │   │   └── CLAUDE.md
│   │   ├── autofix/             ← correções automáticas
│   │   │   └── CLAUDE.md
│   │   ├── matching/            ← similaridade textual
│   │   │   └── CLAUDE.md
│   │   ├── reports/             ← geração de relatórios
│   │   │   └── CLAUDE.md
│   │   └── session/             ← persistência e invalidação
│   │       └── CLAUDE.md
│   │
│   └── cli/                     ← interface fina (Typer)
│       ├── CLAUDE.md
│       ├── main.py
│       └── commands/
│
├── tests/
│   ├── CLAUDE.md
│   ├── unit/
│   ├── integration/
│   └── fixtures/                ← XLSX de teste
│
└── docs/
```

---

## 4. Arquitetura — Clean Architecture leve

Fluxo de dependência (uma direção apenas):

```
cli  →  core/application  →  core/domain
                ↓
        core/{excel,parsers,validators,autofix,matching,reports,session}
                            (infraestrutura/implementações)
```

**Regras invioláveis:**

- `core/domain/` **não importa nada** além de stdlib e `typing`.
- `core/application/` importa apenas de `core/domain/` e define **protocolos** para o que precisa de fora.
- `core/{excel,parsers,...}` implementa os protocolos definidos em `application/`.
- `cli/` importa apenas de `core/application/` (use cases). **Nunca importa pandas, openpyxl, etc. diretamente.**
- Inversão de dependência: use cases recebem implementações via construtor.

**Por quê:** quando a Fase 2 (FastAPI + Next.js) chegar, basta escrever um adapter web sobre os mesmos use cases. Nada do core muda.

---

## 5. Sessão persistida

Comandos compartilham estado via `.reconciler/` na raiz onde o comando é executado:

```
.reconciler/
├── session.json     ← metadata: arquivos, hashes SHA-256, timestamp, versão
└── data/
    └── <table_id>.parquet   ← um parquet por tabela identificada
```

**Invalidação:**
- Cada arquivo carregado tem seu hash SHA-256 salvo em `session.json`.
- Antes de qualquer comando que use a sessão, recalcular o hash do arquivo original.
- Se hash divergir → sessão marcada como `stale`. Comandos param e exigem `reconciler load` novamente ou flag `--force`.
- Se `.reconciler/` não existir → erro claro pedindo `load` primeiro.

**Nunca sobrescreva o XLSX original.** Exports vão para um caminho explícito passado pelo usuário.

---

## 6. TDD — obrigatório

**Toda PR segue o ciclo:**

1. Escreva o(s) teste(s) primeiro, com os resultados esperados.
2. Rode os testes — devem **falhar** pelo motivo certo.
3. Implemente o mínimo para passar.
4. Refatore com testes verdes.
5. Commit dividindo: `test:` antes, `feat:` depois (ou squash se preferir, mas a ordem dos commits importa para o review).

**Cobertura:**
- `core/`: mínimo **80%**. PR não passa abaixo disso.
- `cli/`: sem exigência (testada via integração).

**Fixtures:** XLSX de teste em `tests/fixtures/`. Crie planilhas pequenas e nomeadas pelo cenário (`empty_sheet.xlsx`, `duplicates_in_col_a.xlsx`).

---

## 7. Workflow Git (Gitflow + Conventional Commits)

**Branches:**
- `main` — estável, sempre deployable
- `develop` — integração
- `feature/<slug>` — novas features
- `fix/<slug>` — bugs
- `chore/<slug>` — infra, build, deps
- `docs/<slug>` — só documentação
- `refactor/<slug>` — mudanças sem alterar comportamento

**Commits — Conventional Commits:**
```
<tipo>(<escopo opcional>): <descrição imperativa em minúsculas>

[corpo opcional]

[footer opcional]
```

Tipos: `feat`, `fix`, `chore`, `docs`, `refactor`, `test`, `style`, `perf`, `build`, `ci`.

Exemplos:
- `test(validators): add empty cell detection cases`
- `feat(validators): implement empty cell validator`
- `chore(docker): add dev compose with volume mount`

**PRs:**
- Toda branch `feature/*`, `fix/*`, etc → PR para `develop`.
- Apenas `develop` → `main` (em momentos de release).
- **Um PR = uma etapa do `IMPLEMENTATION_PLAN.md`**. Não junte etapas.
- Título do PR: mesmo formato do commit principal.
- Corpo do PR deve responder:
  1. Qual etapa do plano (link ao número).
  2. O que mudou.
  3. Como testar.
  4. Checklist (ver §10).

**Worktrees:** use **só quando** múltiplas etapas independentes podem progredir em paralelo (ex: validators e autofix sem dependência mútua). Caso contrário, branch normal.

---

## 8. Como executar tarefas (você, agente)

Para cada tarefa atribuída:

1. **Releia este `CLAUDE.md`** e o `IMPLEMENTATION_PLAN.md`.
2. Identifique a etapa exata. Se não estiver no plano, **pare e pergunte** — não invente etapas.
3. Leia o `CLAUDE.md` de cada diretório que vai tocar.
4. Crie a branch com prefixo correto.
5. Escreva testes primeiro (TDD).
6. Implemente.
7. Rode `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`, `uv run mypy src/reconciler/core`.
8. Atualize mini-CLAUDE.md dos diretórios que mudaram, se necessário.
9. Abra o PR para `develop` com o checklist preenchido.

**Liberdade editorial:** você pode editar qualquer arquivo dentro do escopo da etapa. Fora do escopo, só com justificativa no PR (ex: corrigir typo descoberto no caminho).

**Quando parar e perguntar:**
- Etapa ambígua ou contraditória com o plano.
- Necessidade de nova dependência.
- Decisão de arquitetura que afeta outras etapas.
- Cobertura caindo abaixo de 80% sem alternativa óbvia.

---

## 9. Mini-CLAUDE.md por diretório

**Toda pasta com código tem um `CLAUDE.md` enxuto.** Quando criar uma pasta nova, crie o mini também.

**Template (máx ~30 linhas):**

```markdown
# <nome do diretório>

## Propósito
Uma frase. O que esta pasta resolve.

## Responsabilidades
- Bullet curto
- Bullet curto
- Bullet curto

## Não-responsabilidades
- O que NÃO entra aqui (e onde entra)

## API pública
Lista do que é exportado em `__init__.py`. Resto é privado (`_funcao`).

## Padrões
- Convenções específicas desta pasta
- Ex: "validators retornam `list[Issue]`, nunca lançam exceção"

## Dependências permitidas
- Imports permitidos. Ex: "apenas `core/domain` e stdlib"

## Testes
Caminho dos testes desta pasta.
```

**Exemplo preenchido** (`src/reconciler/core/validators/CLAUDE.md`):

```markdown
# core/validators

## Propósito
Regras que detectam problemas em `Table`s carregadas. Não corrigem nada — apenas descrevem o que está errado.

## Responsabilidades
- Implementar o protocolo `Validator` definido em `core/domain/protocols.py`.
- Receber uma `Table` e retornar `list[Issue]`.
- Cobrir: campos vazios, duplicidades, inconsistências textuais, similaridade.

## Não-responsabilidades
- Não corrigem dados → `core/autofix/`.
- Não orquestram execução → `core/application/use_cases/validate.py`.
- Não renderizam output → `cli/`.

## API pública
Exportado em `__init__.py`:
- `EmptyCellsValidator`
- `DuplicatesValidator`
- `TextInconsistenciesValidator`
- `SimilarityValidator`

## Padrões
- Validators **nunca lançam exceção** por dados inválidos. Erros viram `Issue`s.
- Stateless ou recebem config no construtor.
- `Issue` deve ter: `severity`, `type`, `table_id`, `column_id` (opcional), `row_index` (opcional), `message`.

## Dependências permitidas
- `core/domain/*`, stdlib, `rapidfuzz` (apenas similarity).
- Proibido: `pandas`, `openpyxl`, `typer`, `rich`, `cli/*`.

## Testes
`tests/unit/core/validators/`. Cobertura mínima: 90%.
```

**Regras:**
- Mantenha enxuto. Se passar de 50 linhas, refatore o conteúdo.
- Atualize quando a API pública ou padrões mudarem.
- Não duplique conteúdo do `CLAUDE.md` raiz — referencie.

---

## 10. Checklist de PR (cole no corpo do PR)

```markdown
## Etapa
PR #<N> do IMPLEMENTATION_PLAN.md — <título>

## Mudanças
- ...

## Como testar
```bash
uv run pytest tests/<...>
```

## Checklist
- [ ] Testes escritos antes da implementação (TDD)
- [ ] `uv run pytest` passa
- [ ] `uv run ruff check` sem erros
- [ ] `uv run ruff format --check` sem diffs
- [ ] `uv run mypy src/reconciler/core` sem erros
- [ ] Cobertura do core ≥ 80%
- [ ] Mini-CLAUDE.md atualizados nos diretórios tocados
- [ ] Sem novas dependências (ou justificadas acima)
- [ ] Branch correta (`feature/`, `fix/`, etc → `develop`)
- [ ] Commits seguem Conventional Commits
```

---

## 11. Anti-padrões (não faça)

- ❌ Importar `pandas` ou `openpyxl` em `cli/` ou `core/domain/` ou `core/application/`.
- ❌ Sobrescrever XLSX original.
- ❌ Lógica de negócio dentro de comandos Typer.
- ❌ `print()` no core. Use logging ou retorne dados; quem renderiza é a CLI.
- ❌ Testes que dependem de ordem de execução ou de fixtures globais mutáveis.
- ❌ Commits "WIP", "fix", "ajustes". Mensagens descritivas sempre.
- ❌ PR fora do escopo da etapa.
- ❌ Esquecer de atualizar mini-CLAUDE.md.

---

## 12. Comandos de referência

```bash
# Setup local (sem Docker)
uv sync

# Dentro do Docker (preferido)
docker compose up -d
docker compose exec app bash

# Testes
uv run pytest
uv run pytest --cov=src/reconciler/core --cov-report=term-missing

# Qualidade
uv run ruff check .
uv run ruff format .
uv run mypy src/reconciler/core

# CLI (após instalação)
uv run reconciler --help
uv run reconciler load tests/fixtures/sample.xlsx
uv run reconciler validate
uv run reconciler autofix
uv run reconciler export out.xlsx
```

---

## 13. Fora de escopo (Fase 1)

Não implemente nada relacionado a: IA generativa, OCR, edição de PDFs, autenticação, multiusuário, sincronização em nuvem, banco de dados persistente, interface web. Estes virão em fases posteriores.

A arquitetura **deve permitir** essas extensões — mas elas não são tarefa atual.
