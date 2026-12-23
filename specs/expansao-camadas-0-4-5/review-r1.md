# Summary

- **Veredito geral:** `APPROVE_WITH_NOTES`
- **Revisão:** r1 (independente, read-only)
- **Diff revisado:** `7506284..15e48f3` (branch `feat/expansao-camadas-0-4-5`, HEAD `15e48f3a06f419b54da9db359ef2ff93035899f2`)
- **Worktree:** `spec-expansao-camadas-0-4-5`
- **Escopo alterado:** `787` arquivos (`README.md`: 1, `conhecimento/`: 76, `docs/`: 1, `ferramentas/`: 3, `fontes/`: 677, `verificacoes/`: 21, `web/`: 8).
- **Integridade de preservação e segredos:**
  - `fontes/LE/`: **0 alterações** (preservado intacto).
  - `build/`, `specs/`, `.env`: **0 arquivos rastreados no git**.
  - Varredura de segredos no diff: **nenhuma chave real ou segredo commitado** (apenas a mensagem instrutiva `GEMINI_API_KEY=AIza...` em `web/llm.py:334` e o token fictício de teste `AQ.Ab8FAKE_TOKEN_NAO_VAZAR_999` em `web/test_llm.py:181`).
- **Blockers / Majors:** `0` blockers, `0` majors. Há `5` achados `minor` e `6` `nit` (mais `1` limite de verificação externa documentado da chave Gemini live), nenhum impedindo integração.
- **Nota sobre `ext__spec_cycle__attach`:** chamado conforme instrução, retornou `tool_invalid_input: invalid tool request`; revisão prosseguiu normalmente.

## Tabela de achados

| ID | Severidade | Arquivo/Linha | Descrição | Ação recomendada |
|---|---|---|---|---|
| `REV-001` | `minor` | `ferramentas/extrair_apoio.py:61` | `OP_PERGUNTA_RE` não casa `Pergunta –` nem `Pergunta (...) –`, deixando 21 blocos `resposta` de `OP` (`OP-p2c01-i0003-2`…`OP-p2c01-i0036-3`) sem `tipo: "pergunta"` no bloco anterior (que ficou como `texto`). | Estender `OP_PERGUNTA_RE` para cobrir `Pergunta(?:\s*\([^)]*\))?` e reextrair `OP` em rodada de polimento; avaliar incluir `OP` em `OBRAS_PERGUNTA_OBRIGATORIA` em `web/llm.py:50`. |
| `REV-002` | `minor` | `ferramentas/extrair_apoio.py:325-332`, `ferramentas/extrair_re.py:274-281` | 458 blocos em `OP` (24), `QEE` (28) e `RE-1858`–`RE-1869` (406) contêm artefato tipográfico `"- -"` (ex.: `deve- -se`, `julgá- -las`, `produzir- -se`) oriundo de quebra de linha após hífen. | Normalizar `"- -"` (quando gerado na junção de linhas hifenizadas) em rodada futura de polimento da Camada 0. |
| `REV-003` | `minor` | `web/llm.py:326-336` | Em `_diagnosticar_erro_http`, HTTP 401 com `provedor == "gemini"` e chave não-`AIza` emite `ACCESS_TOKEN_TYPE_UNSUPPORTED` fixo mesmo se o corpo HTTP trouxer outro motivo. | Emitir `ACCESS_TOKEN_TYPE_UNSUPPORTED` apenas quando presente em `detalhe_up`; caso contrário, informar formato não-`AIza` e incluir `status`/`reason` sanitizado da resposta. |
| `REV-004` | `minor` | `web/llm.py:459-474` | Fallback em `_bloco_resposta_tem_pergunta` (linha 471) aceita qualquer `tipo = 'pergunta'` na mesma unidade sem exigir `ordem < ?`. | Exigir `ordem < ?` estritamente (não afeta `LE`/`QEE` atuais, que têm `0` respostas sem pergunta anterior, mas protege contra regressão futura). |
| `REV-005` | `minor` | `web/crivo.py:509-537` | No filtro agregado `obra=RE`, `b.buscar_texto` roda com `obra=None` e `limite_blocos=limite` antes de filtrar `blocos_relacionados_grafo` por `RE-*`; como os nós das Camadas 1–3 citam apenas o Pentateuco, essa lista tende a vir vazia. | Tornar explícito `blocos_relacionados_grafo = []` para `obra=RE` (evitando consulta de blocos de grafo desperdiçada) ou documentar o escopo do grafo. |
| `REV-006` | `nit` | `verificacoes/piloto/V15_fatalidade_e_livre_arbitrio.md:27`, `verificacoes/piloto/V20_desigualdade_e_propriedade.md:34` | `V15 A2` cita `LE-q0851-2` e `LE-q0861-3` sem incluir `LE-q0851-1`/`LE-q0861-1` nesse átomo; `V20 A3` cita `LE-q0884-2` sem `LE-q0884-1` nesse átomo (todas as perguntas estão presentes em outros átomos e no corpo MD). | Incluir os `bloco_id` de pergunta correspondentes também em `V15 A2` e `V20 A3` para consistência por átomo isolado. |
| `REV-007` | `nit` | `web/static/app.js:331`, `web/static/app.js:744` | Condição `bl.tipo !== "pergunta"` não exclui `"subpergunta"` (diferente de `web/llm.py:280` e `web/crivo.py:442`). | Usar `!["pergunta", "subpergunta"].includes(bl.tipo)` em ambos os trechos. |
| `REV-008` | `nit` | `ferramentas/extrair_apoio.py:518` | Expressão morta `and False` no cálculo de `tipo_p`. | Simplificar diretamente para `bloco = Bloco("texto", ln.texto, [pi])`. |
| `REV-009` | `nit` | `web/crivo.py:770-778` | `base_consultada` em `llm_aterrado` lista as 19 obras (universo da busca FTS5), embora `_montar_prompts` envie no máximo 14 blocos ao modelo. | Manter `base_consultada` como universo pesquisado, mas mencionar na `nota_transparencia` do modo `llm_aterrado` que o modelo avaliou os trechos recuperados (top-N). |
| `REV-010` | `nit` | `web/llm.py:441` | URL Gemini interpola `cfg.modelo` sem normalizar eventual prefixo `models/` e envia a chave via query string `?key=...`. | Aplicar `cfg.modelo.removeprefix("models/")` e considerar cabeçalho `x-goog-api-key`. |
| `REV-011` | `nit` | `fontes/RE-*/re_*.jsonl` | Ruídos residuais isolados em blocos curtos (`tiny_texto`), como `RE1858-m04-002-90 ('da')` e `RE1868-m04-001-19 ('o')` (a maioria dos 112 blocos curtos são algarismos romanos/números de seção legítimos). | Registrar para limpeza oportunista em futura reextração de `extrair_re.py`. |

## Checklist dos critérios de aceitação (`_spec.md`)

- [x] `ferramentas/verificar.py --estrito --index` (executado `--estrito` em modo read-only): `0` erros e `0` avisos sobre todas as camadas (`19` obras, `45.525` blocos, `418` nós, `421` arestas de conhecimento, `20` verificações).
- [x] `ferramentas/compilar.py`: `build/crivarium.db` verificado em modo read-only com `PRAGMA integrity_check = ok`, `PRAGMA foreign_key_check = []`, commit `15e48f3`, `19` obras, `6.282` unidades, `45.525` blocos, `418` nós, `1.657` arestas, `20` verificações.
- [x] Camada 5 (`V01–V20`):
  - [x] `V01–V08` revisados com cruzamento multi-obra (`LE`, `LM`, `ESE`, `CI`, `AG`, `OP`, `QEE`) e `base_consultada`/`cobertura_completa`/`obras_faltantes_relevantes` exatos (0 obras extras ou não utilizadas).
  - [x] `V09–V20` criados cobrindo todos os 12 temas exigidos.
  - [x] Citações literais 100% validadas por `verificar.py --estrito`; todos os 20 casos fazem self-match em `_casar_verificacao_existente` e têm `bloco_destaque` não-pergunta com contexto completo no inspetor. *(Ver `REV-006` nit para 3 átomos em `V15`/`V20`.)*
- [x] Camadas 1–3 (Onda 4):
  - [x] `+8` Conceitos (`56` total), `+58` Proposições (`266` total), `+7` Princípios (`45` total) e ampliação de `PR-PLURALIDADE-MUNDOS` (`ESE`/`AG`), cobrindo todos os temas da spec; 100% das citações literais validadas por `verificar.py --estrito`.
- [x] Camada 0 (`OP`, `QEE`, `RE-*`):
  - [x] Extratores determinísticos `ferramentas/extrair_apoio.py` e `ferramentas/extrair_re.py` gerando `fonte.json`, `estrutura.json`, `<obra>.jsonl`, `textos.jsonl`, `itens/*.md`, `textos/*.md` e `relatorio.txt`.
  - [x] `OP` (`223` un., `1.660` bl.), `QEE` (`265` un., `1.371` bl., `0` respostas sem pergunta) e `RE-1858`–`RE-1869` (`2.627` un., `30.819` bl., `25.74 MB` em disco) com `Anomalias: nenhuma` em todos os 14 `relatorio.txt`, integrados ao compilador, API (`web/crivo.py`) e UI (`index.html`, `app.js`, `styles.css`).
  - [x] `fontes/LE/` preservado intacto (0 linhas alteradas).
- [x] Motor LLM e testes:
  - [x] Tratamento sanitizado de erros HTTP 401/403/404/429 sem expor chaves/tokens; prompt multi-obra respeita `M-HIERARQUIA` (Pentateuco primário vs. apoio complementar) e regra contextual `LE`/`QEE`; regex `isBlockId` em `web/static/app.js:91` casa 100% dos prefixos das 19 obras (`0` não casados).
  - [x] Bateria automatizada offline cobrindo `M-ANTI-ALUCINACAO`, casos adversariais (IDs inventados, veredito sem citação, JSON malformado, resposta sem pergunta) e matching `V01–V20`.
  - [x] `python3 -m unittest discover ferramentas -v` (`21/21` OK), `python3 -m unittest web/test_api.py web/test_llm.py -v` (`14/14` OK) e `node --check web/static/app.js` (OK).
  - [x] `README.md`, `docs/decisoes.md`, `conhecimento/log.md` e `conhecimento/index.md` atualizados e com números coerentes com o repositório e `build/crivarium.db`.
- [x] Revisão independente read-only concluída (este documento).
- [ ] *Fora de escopo / bloqueio externo documentado:* chamada live contra a API Gemini permanece pendente de credencial AI Studio (`AIza...` + `gemini-2.5-flash`) ou provedor alternativo (Ollama/OpenAI/Anthropic).

# Blockers

Nenhum blocker ou defeito `major` confirmado no diff `7506284..15e48f3`.

# Nits

## REV-001 [open]: Respostas em OP sem tipo `pergunta` no bloco precedente
Location: ferramentas/extrair_apoio.py:61
Summary: A regex `OP_PERGUNTA_RE` aceita apenas `P.` e `Questão`, mas `OP` Parte 2 Cap. 1 também usa `Pergunta –` e `Pergunta (...) –`. Isso deixa 21 blocos `tipo: "resposta"` (`OP-p2c01-i0003-2`…`OP-p2c01-i0036-3`) precedidos por pergunta classificada como `tipo: "texto"`.
Evidence: Inspeção JSONL de `fontes/OP/op.jsonl` mostrou `OP-p2c01-i0003-1 [texto]: 'Pergunta (Ao Espírito Z) – ...'` seguido de `OP-p2c01-i0003-2 [resposta]: 'Resposta – Sim.'`, e `OP-p2c01-i0004-3 [texto]: 'Pergunta – ...'` seguido de `OP-p2c01-i0004-4 [resposta]: 'Resposta – Era o teu Espírito familiar.'`.
Requirement: Regra de contexto (`_dx.md` / `docs/decisoes.md`): nunca exibir resposta sem sua pergunta original; qualidade de extração da Camada 0.

## REV-002 [open]: Artefato tipográfico `"- -"` na deshifenização de OP, QEE e RE-*
Location: ferramentas/extrair_apoio.py:325-332
Summary: A junção de linhas hifenizadas preserva duplo hífen com espaço (`"- -"`) em 458 blocos distribuídos entre `OP` (24), `QEE` (28) e `RE-1858`–`RE-1869` (406; ex.: `RE-1861`: 50, `RE-1867`: 46).
Evidence: Exemplos literais encontrados em JSONL: `OP-p1c01-i0008-2` (`"deve- -se"`), `QEE-c01-i0008-3` (`"julgá- -las"`), `RE1859-m01-002-2` (`"produzir- -se"`), `RE1861-m01-001-37` (`"(Dar-lhe- -emos"`). Mesmo comportamento em `ferramentas/extrair_re.py:274-281`.
Requirement: Qualidade do texto extraído da Camada 0 em `OP`, `QEE` e `RE-*`.

## REV-003 [open]: Mensagem de erro HTTP 401 Gemini assume `ACCESS_TOKEN_TYPE_UNSUPPORTED` fixo
Location: web/llm.py:326-336
Summary: Quando `cfg.provedor == "gemini"` e `cfg.api_key` não começa com `"AIza"`, `_diagnosticar_erro_http` retorna a string fixa `ACCESS_TOKEN_TYPE_UNSUPPORTED` mesmo se o corpo da resposta 401 informar outro motivo.
Evidence: Condição `if cfg.provedor == "gemini" and ("ACCESS_TOKEN_TYPE_UNSUPPORTED" in detalhe_up or (cfg.api_key and not cfg.api_key.startswith("AIza"))):` leva sempre à mesma mensagem com `ACCESS_TOKEN_TYPE_UNSUPPORTED` hardcoded.
Requirement: Diagnóstico claro e preciso de erros HTTP 401/403/404/429 em `web/llm.py`.

## REV-004 [open]: Fallback de `_bloco_resposta_tem_pergunta` ignora ordem dos blocos
Location: web/llm.py:459-474
Summary: Caso não exista `pergunta`/`subpergunta` com `ordem < ?`, o fallback na linha 471 verifica qualquer `tipo = 'pergunta'` na unidade sem restringir `ordem < ?`.
Evidence: Query `SELECT 1 FROM blocos WHERE unidade_id = ? AND tipo = 'pergunta' LIMIT 1`. Em `LE` e `QEE` atuais não há ocorrência (`resp_sem_perg = 0`), sendo risco latente apenas para dados futuros ou fixtures invertidas.
Requirement: Trava contextual de nunca aceitar resposta sem pergunta pareada (`web/llm.py`).

## REV-005 [open]: Filtro agregado `obra=RE` consulta blocos de grafo fora de `RE-*`
Location: web/crivo.py:509-537
Summary: Em `buscar_avancada(..., obra="RE")`, `b.buscar_texto` executa com `obra=None` e `limite_blocos=limite`, e depois descarta de `blocos_relacionados_grafo` tudo que não começa com `RE-`. Como os nós das Camadas 1–3 citam apenas o Pentateuco, `blocos_relacionados_grafo` tende a resultar vazio.
Evidence: Linhas 504 e 535–537 de `web/crivo.py`. A busca direta (`blocos_busca_direta`) via `sql_re` funciona corretamente e passa em `web/test_api.py:143-146`.
Requirement: Comportamento consistente do filtro de `Revista Espírita` em `web/crivo.py`.

## REV-006 [open]: Três citações de resposta em `LE` sem a pergunta no mesmo átomo
Location: verificacoes/piloto/V15_fatalidade_e_livre_arbitrio.md:27
Summary: Em `V15 A2`, `LE-q0851-2` e `LE-q0861-3` aparecem sem `LE-q0851-1`/`LE-q0861-1` no mesmo `afirmacoes_atomicas[].blocos_citados`; o mesmo ocorre em `V20 A3` (`verificacoes/piloto/V20_desigualdade_e_propriedade.md:34`) com `LE-q0884-2` sem `LE-q0884-1`.
Evidence: Varredura Python sobre `V01–V20` encontrou exatamente esses 3 casos. Nos três casos, a pergunta consta no átomo anterior (`V15 A1` e `V20 A2`) e no corpo Markdown do arquivo.
Requirement: Regra de nunca exibir resposta sem pergunta original em `V01–V20`.

## REV-007 [open]: UI verifica apenas `tipo !== "pergunta"`, sem `"subpergunta"`
Location: web/static/app.js:331
Summary: Tanto em `buildNodeInspectorHtml` (linha 331) quanto em `renderSearchResults` (linha 744), a condição `bl.pergunta_questao && bl.tipo !== "pergunta"` não exclui `bl.tipo === "subpergunta"`, divergindo de `web/llm.py:280` e `web/crivo.py:442`.
Evidence: Comparação direta entre `web/static/app.js:331,744` e `web/llm.py:280` / `web/crivo.py:442`.
Requirement: Consistência entre backend e frontend na exibição de pergunta/subpergunta.

## REV-008 [open]: Condição morta `and False` em `extrair_apoio.py`
Location: ferramentas/extrair_apoio.py:518
Summary: O ternário que escolhe `tipo_p` contém `and False`, tornando o ramo `"resposta"` inalcançável.
Evidence: Linha 518: `tipo_p = "resposta" if (... and False) else "texto"`.
Requirement: Clareza e manutenibilidade do código.

## REV-009 [open]: `base_consultada` em `llm_aterrado` lista as 19 obras vs. recorte de 14 blocos
Location: web/crivo.py:770-778
Summary: No modo `llm_aterrado` sem filtro de obra, `base_consultada` reporta todas as 19 obras (o universo consultado pelo FTS5), enquanto `_montar_prompts` envia ao modelo no máximo 14 blocos (`web/llm.py:288`).
Evidence: `web/crivo.py:778,814` e `web/llm.py:288`.
Requirement: Transparência epistêmica na fronteira de cobertura.

## REV-010 [open]: Normalização de `models/` e transporte da chave no endpoint Gemini
Location: web/llm.py:441
Summary: `cfg.modelo` é interpolado diretamente na URL sem remover eventual prefixo `models/`, e a chave é enviada via query string `?key=...`.
Evidence: Linha 441: `url = f"{cfg.base_url}/v1beta/models/{cfg.modelo}:generateContent?key={cfg.api_key}"`.
Requirement: Robustez e boas práticas de segurança em `web/llm.py`.

## REV-011 [open]: Pequenos ruídos isolados em `tiny_texto` da Revista Espírita
Location: fontes/RE-1858/re_1858.jsonl
Summary: Entre os blocos de `tipo: "texto"` com até 2 caracteres em `RE-*` (112 no total), a maioria são algarismos romanos/números de seção legítimos, mas há resíduos isolados como `RE1858-m04-002-90 ('da')` e `RE1868-m04-001-19 ('o')`.
Evidence: Auditoria Python sobre todos os JSONL principais de `RE-1858`–`RE-1869`.
Requirement: Qualidade de texto extraído da Camada 0.

# Evidence

Comandos read-only executados no worktree `/home/joao/.compozy/worktrees/video-space/spec-expansao-camadas-0-4-5`:

- `git rev-parse HEAD && git branch --show-current && git status --short && git log --oneline 7506284..15e48f3 && git diff --stat 7506284..15e48f3` → HEAD `15e48f3a06f419b54da9db359ef2ff93035899f2`, 787 arquivos alterados.
- `git diff 7506284..15e48f3 -- fontes/LE/` → vazio (intacto).
- `git ls-files build specs .env` → vazio (não rastreados).
- Varredura de segredos em `git diff 7506284..15e48f3` → apenas literal documental `AIza...` e token fictício de teste.
- `python3 ferramentas/verificar.py --estrito` → `OK` (0 erros, 0 avisos; 19 obras, 45.525 blocos, 418 nós, 421 arestas, 20 verificações).
- `python3 -m unittest discover ferramentas -v` → `Ran 21 tests in 5.101s — OK`.
- `python3 -m unittest web/test_api.py web/test_llm.py -v` → `Ran 14 tests in 7.883s — OK`.
- `node --check web/static/app.js` → `NODE OK`.
- Inspeção read-only de `build/crivarium.db` (`mode=ro`): `integrity_check = ok`, `foreign_key_check = []`, `git_commit = 15e48f3`, `19` obras, `6282` unidades, `45525` blocos, `418` nós, `1657` arestas, `20` verificações; `crivarium.db` = `68044.0 KB`, `grafo.json` = `311.7 KB`.
- Scripts Python read-only de auditoria:
  - Integridade JSONL das 19 obras (`dup=0`, `empty=0`, `soft_hyph=0`, `ctrl=0` em `OP`/`QEE`/`RE-*`; `resp_sem_perg`: `LE=0`, `QEE=0`, `OP=21`, `CI=123` pré-existente).
  - Contagem de artefatos `"- -"` em `OP`, `QEE` e `RE-*` (`458` blocos no total).
  - Coerência de `V01–V20` (`base_consultada` == obras citadas, `bloco_destaque` não-pergunta, self-match 20/20, checagem Q&A por átomo).
  - Prefixos de `bloco_id` vs. regex `isBlockId()` em `web/static/app.js:91` (`0` não casados).
  - Varredura de interpolações sem `esc()` em `web/static/app.js` (nenhuma vulnerabilidade XSS confirmada).
  - Contagem de nós/arquivos de `conhecimento/` e `verificacoes/` e tamanhos em disco (`RE-*`: `25.74 MB`; `OP+QEE`: `2.69 MB`), batendo com `README.md`, `docs/decisoes.md` e `conhecimento/log.md`.

# Deferred Or Follow-Up

- **Bateria LLM live (limite de verificação externa):** não executada porque o `.env` local contém chave Gemini não-`AIza...` e `CRIVARIUM_LLM_MODEL=gemini-4-hydrogen`, resultando em bloqueio externo `HTTP 401 ACCESS_TOKEN_TYPE_UNSUPPORTED` (documentado em `_spec.md`, `README.md` e `docs/decisoes.md`). `.env` não foi lido nem modificado.
- **Reextração de `fontes/LE/` (FEB 2026, 528 p.):** fora de escopo nesta spec; `fontes/LE/` (Guillon Ribeiro, 338 p.) preservado intacto.
- **Achado pré-existente fora do diff:** `fontes/CI/` apresenta `123` blocos `resposta` sem `pergunta` anterior na mesma unidade (não introduzido por este diff, fora do escopo de alterações).
- **Atenção para follow-up:** `REV-001`–`REV-005` (`minor`) e `REV-006`–`REV-011` (`nit`) são melhorias pontuais seguras para uma rodada de polimento ou próxima slice.
