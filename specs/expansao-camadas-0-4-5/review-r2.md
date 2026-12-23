# Summary

- **Veredito geral:** `APPROVE`
- **Revisão:** r2 (independente, read-only)
- **Diff revisado:** `15e48f3..ac1574f` (branch `feat/expansao-camadas-0-4-5`, HEAD `ac1574f0ae75c1c19b8a81235ab1ba8bb528ede0`)
- **Worktree:** `spec-expansao-camadas-0-4-5` (`git status --short` limpo)
- **Escopo alterado:** `250` arquivos (`1.109` inserções, `976` remoções) — código em `ferramentas/` (2), `web/` (4), `verificacoes/piloto/` (2), documentação/`.env.example` (4), e reextração de `fontes/OP/` (44), `fontes/QEE/` (28) e `fontes/RE-1858`–`RE-1869` (166).
- **Preservação e segredos:**
  - `fontes/LE/`, `fontes/CI/` e `build/`: **0 alterações** no diff `15e48f3..ac1574f` e **0 arquivos não rastreados**.
  - `.env`: inexistente no worktree e não rastreado (`git ls-files .env` vazio); não foi lido nem acessado.
  - Varredura de segredos sobre `.env.example`, `README.md`, `docs/decisoes.md`, `conhecimento/log.md` e `web/`: **nenhum segredo/chave real vazou** (apenas placeholder `# GEMINI_API_KEY=AQ....` em `.env.example:17` e a chave fictícia de teste `AQ.FakeTestKeyHeader12345` em `web/test_llm.py:503`).
- **Disposição geral:** `REV-001`–`REV-010` **todos `resolved`** com evidência direta em código, JSONL, SQLite e testes; `REV-011` permanece intencionalmente **`deferred`** (não bloqueante). `0` blockers e `0` novos defeitos confirmados.
- **Nota sobre `ext__spec_cycle__attach`:** chamado com `{"spec_dir":"/home/joao/Projetos/AI/video-space/specs/expansao-camadas-0-4-5"}`; retornou `tool_invalid_input: invalid tool request`; revisão prosseguiu normalmente.

## Tabela de disposição (`REV-001`–`REV-011`)

| ID | Severidade r1 | Status r2 | Evidência |
|---|---|---|---|
| `REV-001` | `minor` | `resolved` | `ferramentas/extrair_apoio.py:104` estende `OP_PERGUNTA_RE` para `Pergunta(?:\s*\([^)]*\))?`, e linhas `764-774` promovem o bloco imediatamente anterior com `?` quando houver `resposta` sem pergunta precedente; `OP` reextraído (`pergunta: 53 -> 74`, `texto: 1080 -> 1059`, `resposta: 74` em `fontes/OP/relatorio.txt`). Auditoria JSONL e SQLite (`build/crivarium.db`) confirmam **`resp_sem_perg (OP) = 0`**; os 21 blocos alterados de `texto` para `pergunta` (incluindo os 3 via fallback: `OP-p2c01-i0013-9`, `OP-p2c01-i0030-9`, `OP-p2c01-i0036-2`) são perguntas genuínas antes de `Resposta –`. `OP` também foi incluída em `OBRAS_PERGUNTA_OBRIGATORIA` (`web/llm.py:50`) e no prompt (`web/llm.py:215`). |
| `REV-002` | `minor` | `resolved` | `ferramentas/extrair_apoio.py:321-322` e `ferramentas/extrair_re.py:270-271` removem o hífen duplicado após quebra hifenizada (`return esq + dir_[1:]`). `OP`, `QEE` e `RE-1858`–`RE-1869` foram reextraídos; varredura em `build/crivarium.db`, em todos os `*.jsonl` e em todos os `*.md` dessas 14 obras confirma **`0` ocorrências de `"- -"`** (exemplos conferidos: `OP-p1c01-i0008-2` `deve-se`, `QEE-c01-i0008-3` `julgá-las`, `RE1861-m01-001-37` `(Dar-lhe-emos`). Todos os 14 `relatorio.txt` mantêm `Anomalias: nenhuma`. |
| `REV-003` | `minor` | `resolved` | `web/llm.py:327-344` emite `ACCESS_TOKEN_TYPE_UNSUPPORTED` somente quando presente em `detalhe_up`; para outros 401 Gemini inclui `detalhe[:160]` sanitizado sem rotular incorretamente. Validado em `web/test_llm.py:408-429` (`API_KEY_INVALID`, sem `ACCESS_TOKEN_TYPE_UNSUPPORTED` e sem vazamento da chave fictícia). |
| `REV-004` | `minor` | `resolved` | `web/llm.py:484` restringe o fallback de `_bloco_resposta_tem_pergunta` com `AND ordem < ?`. Coberto em `web/test_llm.py:377-395` pela fixture `LE-q9002-1` (resposta em `ordem=1` com pergunta posterior em `ordem=2`). |
| `REV-005` | `minor` | `resolved` | `web/crivo.py:503` passa `limite_blocos=0 if obra_norm == "RE" else limite` e `web/crivo.py:535` define explicitamente `res["blocos_relacionados_grafo"] = []`. Confirmado por `web/test_api.py:147` e por chamada read-only direta `crivo.buscar_avancada(con, "obsessão", obra="RE", limite=5)` (`5` resultados diretos `RE-*`, `0` em grafo, `0` expandidos). |
| `REV-006` | `nit` | `resolved` | `verificacoes/piloto/V15_fatalidade_e_livre_arbitrio.md:27` agora inclui `LE-q0851-1` e `LE-q0861-1`; `verificacoes/piloto/V20_desigualdade_e_propriedade.md:34` agora inclui `LE-q0884-1`. Auditoria Python sobre todos os átomos de `V01–V20` contra o SQLite confirma **`0` átomos com `resposta` sem sua pergunta/subpergunta no mesmo átomo**. |
| `REV-007` | `nit` | `resolved` | `web/static/app.js:331` e `web/static/app.js:744` usam `!["pergunta", "subpergunta"].includes(bl.tipo)`, alinhado a `web/llm.py` e `web/crivo.py`. `node --check web/static/app.js` passou. |
| `REV-008` | `nit` | `resolved` | `ferramentas/extrair_apoio.py:520` removeu o ternário morto com `and False`, simplificando para `bloco = Bloco("texto", ln.texto, [pi])`. |
| `REV-009` | `nit` | `resolved` | `web/crivo.py:802-803` esclarece na `nota_transparencia` do modo `llm_aterrado` que o modelo avaliou `(top-N enviado ao prompt a partir da busca FTS5 sobre o universo listado em base_consultada)`. |
| `REV-010` | `nit` | `resolved` | `web/llm.py:449-453` aplica `cfg.modelo.strip().removeprefix("google/").removeprefix("models/")` e envia a credencial via header `x-goog-api-key` (sem `?key=` na URL). Validado por `test_gemini_header_x_goog_api_key_e_normalizacao_modelo` (`web/test_llm.py:482-533`) cobrindo `google/`, `models/` e `google/models/`. |
| `REV-011` | `nit` | `deferred` | Mantido intencionalmente como `deferred` (não virou blocker). Auditoria read-only confirma `114` blocos `tipo='texto'` com `length(trim(texto)) <= 2` em `RE-*` (incluindo `RE1858-m04-002-90` `'da'` e `RE1868-m04-001-19` `'o'`), sem alterações de `relatorio.txt` em `RE-1858`/`RE-1868`/`RE-1869`. |

# Blockers

Nenhum blocker ou novo defeito confirmado no diff `15e48f3..ac1574f`.

# Nits

Nenhum novo nit confirmado no diff `15e48f3..ac1574f`. Os nits `REV-006`–`REV-010` da r1 foram resolvidos (ver tabela no `# Summary`); `REV-011` segue registrado em `# Deferred Or Follow-Up`.

# Evidence

Comandos read-only executados no worktree `/home/joao/.compozy/worktrees/video-space/spec-expansao-camadas-0-4-5`:

- `git branch --show-current && git rev-parse HEAD && git status --short && git log --oneline -n 10 && git diff --stat 15e48f3..ac1574f` → branch `feat/expansao-camadas-0-4-5`, HEAD `ac1574f0ae75c1c19b8a81235ab1ba8bb528ede0`, working tree limpo, `250 files changed, 1109 insertions(+), 976 deletions(-)`.
- `git diff --name-only 15e48f3..ac1574f -- fontes/LE/ fontes/CI/ build/` e `git ls-files --others --exclude-standard -- fontes/LE/ fontes/CI/ build/` → vazios (intocados).
- `git diff 15e48f3..ac1574f -- .env.example README.md conhecimento/log.md docs/decisoes.md ferramentas/extrair_apoio.py ferramentas/extrair_re.py verificacoes/ web/ fontes/OP/relatorio.txt` → inspecionado integralmente.
- Varredura regex de segredos (`AIza`, `AQ.`, `sk-`, `Bearer`, `ya29.`) nas linhas adicionadas de `.env.example`, `README.md`, `docs/decisoes.md`, `conhecimento/log.md` e `web/` → apenas `AQ.FakeTestKeyHeader12345` em `web/test_llm.py:503`.
- `python3 ferramentas/verificar.py --estrito` → `OK` (`0` erros, `0` avisos; `19` obras, `45.525` blocos, `418` nós, `421` arestas de conhecimento, `20` verificações).
- `python3 -m unittest discover ferramentas -v` → `Ran 21 tests in 5.408s — OK`.
- `python3 -m unittest web/test_api.py web/test_llm.py -v` → `Ran 15 tests in 8.533s — OK` (`36/36` no total).
- `node --check web/static/app.js` → `NODE OK`.
- Auditoria SQLite read-only (`file:build/crivarium.db?mode=ro`):
  - `PRAGMA integrity_check` → `ok`; `PRAGMA foreign_key_check` → `[]`.
  - `meta_build`: `versao_esquema = 2.0`, `git_commit = ac1574f`, `19` obras, `6.282` unidades, `45.525` blocos, `418` nós, `1.657` arestas, `20` verificações (`crivarium.db` = `68044.0 KB`, `grafo.json` = `311.7 KB`).
  - `resp_sem_perg`: `LE = 0`, `QEE = 0`, `OP = 0`, `CI = 123` (pré-existente fora do escopo).
  - `"- -"` em `OP`, `QEE` e `RE-*`: `0` no SQLite, `0` nos JSONL e `0` nos Markdown; todos os 14 `relatorio.txt` com `Anomalias: nenhuma`.
  - `V01–V20` átomos: `0` átomos com `resposta` sem sua pergunta/subpergunta no mesmo átomo.
  - Diff `OP` (`15e48f3..ac1574f`): exatamente `21` mudanças `texto -> pergunta` (todas perguntas reais) e `24` correções de `"- -"`; `QEE`: `28` correções de `"- -"`; `RE-1861`: `50` correções de `"- -"`.
- Teste read-only direto de `crivo.buscar_avancada(con, "obsessão", obra="RE", limite=5)` → `5` blocos diretos `RE-*`, `0` em `blocos_relacionados_grafo`, `0` em `blocos_expandidos_por_conceito`.

# Deferred Or Follow-Up

## REV-011 [open]: Ruídos residuais isolados em `tiny_texto` da Revista Espírita
Location: fontes/RE-1858/re_1858.jsonl
Summary: Mantido intencionalmente como `deferred` nesta rodada S7. Existem `114` blocos `tipo='texto'` com `length(trim(texto)) <= 2` em `RE-*` (a maioria algarismos romanos/números de seção legítimos; amostras isoladas como `RE1858-m04-002-90` `'da'` e `RE1868-m04-001-19` `'o'`).
Evidence: Query SQLite e varredura JSONL read-only em `fontes/RE-*/re_*.jsonl` (`count=114`). (A pequena diferença frente à contagem `112` citada na r1 não decorre de regressão da S7, pois o patch em `extrair_re.py` só remove hífen duplicado após quebra hifenizada e os `relatorio.txt` mantêm os mesmos totais.)
Requirement: Qualidade de texto extraído da Camada 0 (follow-up futuro em eventual reextração de `extrair_re.py`).

### Outros itens de acompanhamento
- **Limite de verificação externa (bateria LLM live):** não foi reexecutada nesta revisão r2 (não há `.env` neste worktree e chamadas externas pagas/com credenciais estão fora do escopo read-only). Os resultados live registrados em `README.md`, `docs/decisoes.md` e `conhecimento/log.md` (`gemini-3.5-flash-lite` e `gemini-4-hydrogen` com chave `AQ.`) são evidência documentada pelo autor, não verificada de forma independente nesta sessão.
- **Pré-existentes fora do escopo S7:** `fontes/CI/` mantém `123` blocos `resposta` sem pergunta anterior na mesma unidade; o Pentateuco contém ocorrências residuais de `"- -"` (`AG`: 20, `CI`: 81, `ESE`: 3, `LM`: 61) anteriores a esta spec.
