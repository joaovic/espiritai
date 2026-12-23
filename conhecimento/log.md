# Log do bundle

Histórico cronológico das revisões. Cada entrada registra o que entrou, o que mudou e o que foi invalidado.

## 2026-12-21

- Criado o bundle inicial a partir do Capítulo I ("De Deus") de *O Livro dos Espíritos*.
- Axiomas estruturais: E1–E4. Premissas de ponte: O1–O2.
- Axiomas de revelação: R1, R2, R3, R8, R9, R10.
- Definições: D1–D2.
- Teoremas: T1 (Universo ≠ Deus), T2 (não há muitos deuses), T3 (acaso não é causa primária), T4 (Deus não tem começo).
- Conjectura: T4B (Deus não tem fim) — falta axioma de ponte.
- Meta: T5 (limite de compreensão).

## 2026-12-21 (acumulação P1, Cap. II–IV)

- Cap. II: R11 (dois elementos gerais), D3 (espírito), D4 (composição), M2 (limites e questões em aberto), T6 (o Universo não é só matéria).
- Cap. III: R12 (Universo obra de Deus), R13 (formação dos mundos), R14 (pluralidade dos mundos habitados), R15 (germens preexistentes), R16 (múltiplas origens humanas), E5 (ponte), T7 (o homem não provém de um único casal).
- Cap. IV: R17 (princípio vital), R18 (destino do princípio vital), O3 (plantas vivem e não pensam), E6 (ponte), T8 (a inteligência não é atributo do princípio vital).

## 2026-12-21 (refinamento dos nós grossos)

- R3 revogado e desdobrado em R3A (imutável), R3B (imaterial), R3C (onipotente), R3D (justo e bom), R3E (infinito em perfeições). "Eterno" passou a T4 (sem começo) + T4B (sem fim, conjectura), e "único" já era T2.
- R11 revogado e desdobrado em R11A (elementos gerais do Universo) e R11B (Deus acima de tudo).
- R17 revogado e desdobrado em R17A (distinto e intermediário) e R17B (dá vida).
- Dependentes atualizados: T4B → R3A; T6 → R11A; T8 → R17B.

## 2026-12-22 (Fase 0 — git, Camada 0 do LE e decisões de arquitetura)

- Repositório inicializado em git (`main`); PDF movido para `fontes/pdf/` (ignorado pelo git).
- Criado `ferramentas/extrair_le.py` e gerada a Camada 0 completa de *O Livro dos Espíritos* em `fontes/LE/` (1.018 itens numerados — 999 questões e 19 exposições — + Introdução, Prolegômenos, notas introdutórias, Conclusão, notas da editora e 8 notas de rodapé, em Markdown e JSONL, com 0 anomalias).
- Registradas as decisões de cânone (Pentateuco de Kardec → Emmanuel e André Luiz), traduções FEB, arquitetura em camadas e direção para aplicativo web/mobile em `docs/decisoes.md`.
- Nenhum nó de `conhecimento/` alterado nesta fase (migração prevista para as Fases 2–3 após o piloto de verificação).

## 2026-12-22 (Fase 1 — Piloto de verificação)

- Criado o piloto em `verificacoes/piloto/` com 8 casos reais (`V01`–`V08`, incluindo "Eu posso ser um alienígena?"), avaliados exclusivamente contra `fontes/LE/` com citações literais no nível de `bloco_id`.
- Consolidados os 6 requisitos revelados pelo piloto em `verificacoes/piloto/README.md` para orientar a especificação do novo esquema na Fase 2.

## 2026-12-22 (Fase 2 — Crivarium, esquema v2, meta-princípios e verificador completo)

- Adotado o nome **Crivarium** para o projeto/aplicativo em `README.md` e `docs/decisoes.md`.
- Formalizado o esquema v2 em `conhecimento/regras.md` cobrindo todas as camadas (`Proposicao`, `Conceito`, `Principio`, `Meta`, `Teorema`, `Axioma`, `Premissa`, `Definicao`, `Verificacao`), arestas tipadas, critérios `E*`/`O*`/`P*` e invariantes de fidelidade literal.
- Criados os 5 meta-princípios fundacionais em `conhecimento/meta/`: `M-HIERARQUIA`, `M-CUEE`, `M-FE-RACIOCINADA`, `M-CIENCIA` e `M-ANTI-ALUCINACAO`.
- Estendido `ferramentas/verificar.py` para validar Camadas 0 a 5 (incluindo trava anti-alucinação de `bloco_id`, checagem de citação literal, coerência de `contradiz`, flag `--estrito`, `--index` e `--dag` atualizados) e criada a suíte de testes `ferramentas/test_verificar.py`.

## 2026-12-22 (Download oficial do acervo da FEB)

- Criado `ferramentas/baixar_fontes.py` e gerado `fontes/catalogo.json` com 20 PDFs oficiais gratuitos do portal da FEB (`febnet.org.br`): Pentateuco completo (Edições Históricas FEB — Guillon Ribeiro / Manuel Quintão), *Obras Póstumas*, *O que é o Espiritismo* e coleção integral da *Revista Espírita* (1858–1869 + Índice Geral, trad. Evandro Noleto Bezerra). Todos verificados com texto selecionável e SHA-256 (armazenados em `fontes/pdf/`, ignorados pelo git).

## 2026-12-22 (Fase 3 — Migração da Parte 1 para o esquema v2)

- Criados 10 Conceitos em `conhecimento/conceitos/` (`C-DEUS`, `C-PANTEISMO`, `C-ACASO`, `C-UNIVERSO`, `C-ESPIRITO`, `C-MATERIA`, `C-CRIACAO`, `C-PLURALIDADE-MUNDOS`, `C-PRINCIPIO-VITAL`, `C-INTELIGENCIA`).
- Criadas 27 Proposições com citação literal verificada contra a Camada 0 em `conhecimento/proposicoes/` (`P-LE-0001-A` … `P-LE-0071-A`, `P-LE-P1C04-A`), restaurando afirmações explícitas antes suprimidas pela minimalidade (`P-LE-0013-A` "Deus é eterno", `P-LE-0013-D` "Deus é único", `P-LE-0014-A`, `P-LE-0071-A`) e desdobrando `M2` em `P-LE-0017-A`, `P-LE-0021-A` e `P-LE-0028-A`.
- Criados 6 Princípios consolidados com teses incompatíveis em `conhecimento/principios/` (`PR-DEUS-CAUSA-ATRIBUTOS`, `PR-TRINDADE-UNIVERSAL`, `PR-CRIACAO-LEIS-NATURAIS`, `PR-PLURALIDADE-MUNDOS`, `PR-PRINCIPIO-VITAL-E-INTELIGENCIA`, `PR-LIMITES-CONHECIMENTO`).
- Revogados os 20 axiomas `R*` legados (com `substituido_por`), adicionados `enunciado` em todos os nós legados, reclassificados `E5`/`E6` (`scope: operacional`) e `O1`/`O2` (`scope: metafisica`), atualizados `M2` e `T5`, e atualizados os 8 teoremas (`T1`–`T8`) com `esquema` explícito e correção lógica de `T8` via `P-LE-P1C04-A`.
- `python3 ferramentas/verificar.py --estrito` passou com **0 erros e 0 avisos** (`94` nós, `73` arestas, `8` verificações, `9/9` testes).

## 2026-12-22 (Compilador SQLite FTS5 + buscador de grafo)

- Implementado `ferramentas/compilar.py`: valida com `--estrito` e compila todo o repositório em `build/crivarium.db` (SQLite relacional + JSON + índices FTS5 com `remove_diacritics 2`) e `build/grafo.json` (pasta `build/` adicionada ao `.gitignore`).
- Implementado `ferramentas/buscar.py`: busca BM25 com expansão automática via grafo de Conceitos (`termos_populares`), inspeção de nós (`--no`) e blocos (`--bloco`), análise de impacto via CTE recursiva (`--impacto`) e saída `--json`.
- Adicionada suíte `ferramentas/test_compilar.py` (`16/16` testes passando junto com `test_verificar.py`).
- Documentada em `docs/decisoes.md` a estratégia open source em dois tempos (SQLite FTS5 agora / mobile offline → PostgreSQL + `JSONB` + `pgvector` na produção web).

## 2026-12-22 (UX segura em buscar.py)

- Corrigido o risco de trechos descontextualizados em `ferramentas/buscar.py`: todo bloco de resposta agora exibe a pergunta/subpergunta original imediatamente anterior (`pergunta_do_bloco`), teses incompatíveis conhecidas aparecem destacadas no topo expandindo proposição e bloco literal de suporte, e foi eliminado o ruído de verificações irrelevantes em fallback `OR`.
- Adicionados testes de regressão em `ferramentas/test_compilar.py` e registradas as regras permanentes de UX segura em `docs/decisoes.md` para o futuro app web/mobile.

## 2026-12-22 (Design System e protótipos Web/Mobile — Google Stitch)

- Incorporado em `design/stitch/` o Design System completo (`crivarium_design_system.md`) e os 4 protótipos HTML/PNG (Passar pelo Crivo, Explorar & Buscar, Grafo de Princípios e Mobile PWA) gerados no Google Stitch.

## 2026-12-22 (Fase 4a — Camada 0 do Pentateuco: LM, ESE, CI e AG)

- Criado `ferramentas/extrair_pentateuco.py` (extrator determinístico baseado em `pdftotext -bbox-layout`) e extraídas as 4 obras restantes do Pentateuco a partir dos PDFs oficiais da FEB (4/2026), com **0 anomalias**, **0 lacunas** e **0 duplicatas**:
  - `fontes/LM/`: 2 partes, 36 capítulos, 350 unidades contínuas, 6 textos auxiliares, 42 rodapés (**2.865 blocos**).
  - `fontes/ESE/`: 28 capítulos, 478 unidades, 4 textos auxiliares, 50 rodapés (**1.417 blocos**).
  - `fontes/CI/`: 2 partes, 19 capítulos, 249 unidades (`p1cXX-iNNNN` e `p2cXX-eNN`), 2 textos auxiliares, 101 rodapés (**2.542 blocos**).
  - `fontes/AG/`: 3 partes, 18 capítulos, 516 unidades, 3 textos auxiliares, 308 rodapés (**1.679 blocos**).
- Expandido `BLOCO_CORPO_RE` em `ferramentas/verificar.py` para validar todos os novos formatos canônicos de `bloco_id`.
- Enriquecidos os meta-princípios com citações literais verificadas: `M-CUEE` (`ESE-introducao-20`, `ESE-introducao-23`), `M-FE-RACIOCINADA` (`ESE-c19-i0007-3`) e `M-CIENCIA` (`AG-c01-i0055-1`, `AG-c01-i0055-2`).
- Promovido `verificacoes/piloto/V06_medium_cobrar_consulta.md` de `INCOMPATIVEL_DERIVADO` (`cobertura_completa: false`) para `INCOMPATIVEL_DIRETO` (`confianca: alta`, `cobertura_completa: true`, `base_consultada: [LE, LM, ESE, CI]`) com citações literais de `ESE-c26-i0007-1`..`i0010-2`, `LM-i0305-1`..`i0307-1`, `LM-i0312-1` e `CI-p1c11-i0004-1`.
- Atualizado `ferramentas/test_compilar.py` para os `11.675` blocos / 5 obras do Pentateuco e adicionados testes de busca entre obras.

## 2026-12-22 (Fase 4b — Onda 1: núcleo estruturante transversal do Pentateuco)

- Criados **12 novos Conceitos** com `termos_populares` em `conhecimento/conceitos/` (`C-REENCARNACAO`, `C-METEMPSICOSE`, `C-PERISPIRITO`, `C-PROGRESSO-ESPIRITUAL`, `C-MEDIUNIDADE`, `C-DESINTERESSE`, `C-LIVRE-ARBITRIO`, `C-CARIDADE`, `C-SUICIDIO`, `C-CASTIGO-PENAS`, `C-COMUNICABILIDADE`, `C-IMORTALIDADE`).
- Criadas **46 novas Proposições literais** verificadas contra `fontes/*/*.jsonl` cobrindo as 5 obras (`LE` P2–P4: 25; `LM`: 4; `ESE`: 7; `CI`: 5; `AG`: 5), com arestas tipadas inter-obras (`confirma`, `refina`, `detalha`).
- Criados **11 novos Princípios consolidados** em `conhecimento/principios/` (`PR-IMORTALIDADE-DA-ALMA`, `PR-PERISPIRITO-UNIAO-ALMA-CORPO`, `PR-REENCARNACAO-E-FINALIDADE`, `PR-ESPIRITO-NAO-RETROGRADA`, `PR-COMUNICABILIDADE-ESPIRITOS`, `PR-MEDIUNIDADE-GRATUITA`, `PR-LIVRE-ARBITRIO-E-RESPONSABILIDADE`, `PR-CARIDADE-E-SALVACAO-UNIVERSAL`, `PR-SUICIDIO-E-RESPEITO-A-VIDA`, `PR-JUSTICA-DIVINA-PENAS-TEMPORARIAS`, `PR-CIENCIA-E-METODO-EXPERIMENTAL`) e ampliado `PR-PLURALIDADE-MUNDOS` com `P-LE-0172-A`, `P-LE-0176-A` e `P-LE-0187-A`.
- Base recompilada (`build/crivarium.db`: `18,98 MB`, `build/grafo.json`: `104,8 KB`) com `163` nós, `154` arestas de conhecimento (`524` no SQLite incluindo ligações a blocos/conceitos) e `0` erros / `0` avisos no `verificar.py --estrito`.
- Atualizados testes de regressão em `ferramentas/test_compilar.py` validando expansão semântica entre obras (`cobrar por consultas mediúnicas`, `reencarnar em animal`, `suicídio`).

## 2026-12-22 (Fase 4b — Onda 2: temas espirituais, morais e sociais do Pentateuco)

- Criados **13 novos Conceitos** em `conhecimento/conceitos/` (`C-OBSESSAO`, `C-POSSESSAO`, `C-ANAMNESE`, `C-CAUSA-EFEITO`, `C-PRECE`, `C-PASSE`, `C-FLUIDO`, `C-ABORTO`, `C-EUTANASIA`, `C-PROPRIEDADE`, `C-DESIGUALDADE-SOCIAL`, `C-MILAGRE`, `C-ESCALA-ESPIRITA`), com `termos_populares`, alertas de uso e ressalva terminológica em `C-EUTANASIA`.
- Criadas **75 novas Proposições literais** verificadas contra `fontes/*/*.jsonl`, cobrindo obsessão/possessão, esquecimento/anamnese, lei de causa e efeito e justiça das aflições, prece, passe/fluidos, aborto/eutanásia, propriedade/desigualdade social, milagres e escala espírita.
- Criados **10 novos Princípios consolidados** em `conhecimento/principios/` (`PR-OBSESSAO-E-LIVRE-ARBITRIO`, `PR-ANAMNESE-E-ESQUECIMENTO`, `PR-CAUSA-EFEITO-E-AFLICOES`, `PR-PRECE-E-COMUNICACAO`, `PR-PASSE-E-FLUIDOS`, `PR-ABORTO-E-RESPONSABILIDADE`, `PR-EUTANASIA-E-INVIOLABILIDADE`, `PR-PROPRIEDADE-E-JUSTICA-SOCIAL`, `PR-MILAGRES-E-LEIS-NATURAIS`, `PR-ESCALA-ESPIRITA`), com `suporte`, `ressalvas` e teses `incompativel_com`.
- Base recompilada (`build/crivarium.db`: `18,97 MB`, `build/grafo.json`: `183,3 KB`) com `261` nós, `250` arestas de conhecimento (`943` no SQLite incluindo ligações a blocos/conceitos) e `0` erros / `0` avisos no `verificar.py --estrito`.
- Atualizados `README.md`, `docs/decisoes.md`, `conhecimento/index.md` e `ferramentas/test_compilar.py` (`18/18` testes passando, com novo teste de busca dos temas da Onda 2).

## 2026-12-22 (Fase 5 — Aplicativo Web MVP local-first)

- Criado `web/crivo.py`: camada de serviços somente leitura sobre `build/crivarium.db` reaproveitando `ferramentas/buscar.py`, com enriquecimento de obras/traduções FEB, subgrafo focado e motor `passar_pelo_crivo` que distingue explicitamente **Caso auditado (Camada 5)** de **Triagem local (FTS5 + grafo)**.
- Criado `web/servidor.py`: servidor HTTP com `ThreadingHTTPServer` (zero dependências externas) expondo `/api/saude`, `/api/obras`, `/api/buscar`, `/api/nos`, `/api/nos/<id>`, `/api/nos/<id>/impacto`, `/api/blocos/<id>`, `/api/grafo`, `/api/verificacoes`, `/api/verificacoes/<id>` e `POST /api/crivo`, além dos arquivos estáticos com proteção contra *path traversal*.
- Criada interface editorial responsiva em `web/static/` (`index.html`, `styles.css`, `app.js`, `manifest.json`) fiel ao Design System `design/stitch/`: abas **Passar pelo Crivo** (painel direito sticky de inspeção literal com pergunta original), **Explorar & Buscar** (filtros por obra/voz/camada e alerta de teses incompatíveis), **Grafo de Princípios** (SVG interativo com zoom/pan, foco por saltos, teses satélite e análise de impacto via CTE recursiva) e bottom-sheet mobile.
- Criada suíte `web/test_api.py` (`6/6` testes passando; `24/24` no total com `ferramentas/`). Recompilado `build/crivarium.db` (`19,4 MB`) e atualizados `README.md` e `docs/decisoes.md`.

## 2026-12-22 (Fase 5b — Motor LLM opcional, trava M-ANTI-ALUCINACAO e UX guiada)

- Criado `web/llm.py` (zero dependências externas) com suporte opcional a endpoints OpenAI-compatíveis (incl. Ollama local), Anthropic e Gemini via `.env`, e trava estrita `M-ANTI-ALUCINACAO`: descarta qualquer `bloco_id`/`no_id` inexistente no SQLite e rebaixa vereditos categóricos sem lastro literal para `NAO_ABORDADO`.
- Integrado `GET /api/llm/status` e seletor de motor (`auto` / `local` / `llm`) em `POST /api/crivo` com fallback transparente para triagem determinística local.
- Criados `./crivarium.sh` (lançador em 1 comando), `.env.example` e ignorado `.env` no `.gitignore`.
- Melhorias de usabilidade e correções encontradas em auditoria visual com `agent-browser`:
  - Corrigido bug crítico onde `[hidden]` era sobrescrito por `display: flex` no `#drawer-sheet` (cobrindo o lado direito da tela).
  - Impedida a autoabertura do drawer de inspeção literal quando o app inicia nas abas `#explorar` ou `#grafo`.
  - Adicionado `Cache-Control: no-store` aos arquivos estáticos no MVP.
  - Adicionados card de onboarding de 3 passos (dispensável), botão `?` com **Guia rápido do Crivarium**, botão **Buscar nos livros** nos resultados do Crivo, botão **Centralizar** no grafo e quebra de camadas grandes do grafo em sub-linhas de até 5 nós.
- Criada suíte `web/test_llm.py` (`4/4` passando; **`28/28` testes no total**). Validado visualmente nas 3 abas, guia rápido e mobile (390×844) sem erros de console.

## 2026-12-22 (Fase 4b — Onda 3: anjos, demônios, ética social, família, sono, destino e superstições)

- Criados **13 novos Conceitos** em `conhecimento/conceitos/` (`C-ANJO`, `C-DEMONIO`, `C-ANJO-GUARDA`, `C-PENA-DE-MORTE`, `C-GUERRA`, `C-CASAMENTO`, `C-DIVORCIO`, `C-FAMILIA`, `C-SONO-SONHOS`, `C-FATALIDADE`, `C-TRABALHO`, `C-SUPERSTICAO`, `C-ADIVINHACAO`), com `termos_populares`, alertas de uso e relações tipadas.
- Criadas **60 novas Proposições literais** validadas contra `fontes/*/*.jsonl` (`LE`, `LM`, `ESE`, `CI` e `AG`).
- Criados **11 novos Princípios consolidados** em `conhecimento/principios/` (`PR-ANJOS-E-DEMONIOS`, `PR-ESPIRITOS-PROTETORES`, `PR-PENA-DE-MORTE`, `PR-GUERRA-E-LEGITIMA-DEFESA`, `PR-CASAMENTO-E-IGUALDADE`, `PR-FAMILIA-E-EDUCACAO`, `PR-EMANCIPACAO-DA-ALMA`, `PR-FATALIDADE-E-ESCOLHA`, `PR-LEI-DO-TRABALHO`, `PR-SEM-SUPERSTICOES`, `PR-INCOGNOSCIBILIDADE-DO-FUTURO`), com `suporte` e teses `incompativel_com`.
- Base validada e recompilada: `345` nós, `335` arestas de conhecimento (`1.297` arestas compiladas em `build/crivarium.db`, `19,25 MB`; `build/grafo.json`, `246,1 KB`), **0 erros e 0 avisos** em `verificar.py --estrito`.
- Atualizados `README.md`, `docs/decisoes.md`, `conhecimento/index.md`, `ferramentas/test_compilar.py` (novo teste `test_busca_onda3_temas_doutrinarios_e_sociais`) e `web/test_api.py` (**`29/29` testes passando**).

## 2026-12-22 (Fase 4b — Onda 4: lacunas morais, animais e mundos habitados)

- Criados **8 novos Conceitos** em `conhecimento/conceitos/` (`C-PERDAO`, `C-INDULGENCIA`, `C-AMOR-AOS-INIMIGOS`, `C-ORGULHO`, `C-HUMILDADE`, `C-EGOISMO`, `C-CARIDADE-MORAL`, `C-ANIMAIS-PRINCIPIO-INTELIGENTE`), com `termos_populares` e relações tipadas.
- Criadas **58 novas Proposições literais** validadas contra `fontes/*/*.jsonl` (`LE`, `ESE` e `AG`), cobrindo perdão e reconciliação, indulgência e combate à maledicência, amor aos inimigos, orgulho e humildade, combate ao egoísmo, caridade material vs. moral, natureza e sobrevivência do princípio inteligente nos animais e pluralidade dos mundos habitados em `ESE`/`AG`.
- Criados **7 novos Princípios consolidados** em `conhecimento/principios/` (`PR-PERDAO-E-RECONCILIACAO`, `PR-INDULGENCIA-E-MALEDICENCIA`, `PR-AMOR-AOS-INIMIGOS`, `PR-ORGULHO-E-HUMILDADE`, `PR-COMBATE-AO-EGOISMO`, `PR-CARIDADE-MATERIAL-E-MORAL`, `PR-ANIMAIS-E-PRINCIPIO-INTELIGENTE`) e ampliado `PR-PLURALIDADE-MUNDOS` com proposições de `ESE` e `AG`.

## 2026-12-22 (Camada 0 — Apoio do Codificador: OP, QEE e Revista Espírita 1858–1869)

- Criado `ferramentas/extrair_apoio.py` e extraídas integralmente as obras complementares *Obras Póstumas* (`fontes/OP/`: `189` unidades principais + `34` textos auxiliares/rodapés = `223` unidades, `1.660` blocos literais, **0 anomalias**) e *O que é o Espiritismo* (`fontes/QEE/`: `234` unidades principais + `31` textos auxiliares/rodapés = `265` unidades, `1.371` blocos literais, **0 anomalias**).
- Criado `ferramentas/extrair_re.py` e extraídos os 12 volumes anuais da *Revista Espírita* (`fontes/RE-1858/` a `fontes/RE-1869/`, trad. Evandro Noleto Bezerra) em granularidade enxuta por artigo/fascículo: `1.060` artigos/unidades principais e `1.567` textos auxiliares/rodapés (`2.627` unidades, `30.819` blocos literais, **0 anomalias** em todos os volumes).
- Mantida a decisão conservadora de preservar `fontes/LE/` (Guillon Ribeiro, 338 p.) intacto para não quebrar referências literais já auditadas.
- Camada 0 consolidada em **19 obras**, **6.282 unidades** e **45.525 blocos literais**.

## 2026-12-22 (Camada 5 V01–V20, robustez LLM, integração multi-obra e QA final)

- Revisados os casos `V01`–`V08` em `verificacoes/piloto/` com cruzamento multi-obra (`LE`, `LM`, `ESE`, `CI`, `AG`, `OP`, `QEE`) e criados `12` novos casos auditados (`V09`–`V20`) cobrindo obsessão/possessão, aborto, eutanásia, anjos/demônios, pena de morte, casamento/divórcio, fatalidade, superstições/talismãs, adivinhação/futuro, prece, passe/magnetismo e desigualdade/propriedade.
- Endurecido `web/llm.py` com diagnóstico claro e sanitizado de erros HTTP 401/403/404/429 (sem expor chaves/tokens), instrução explícita da hierarquia Pentateuco (primário) vs. apoio (`OP`, `QEE`, `RE-*`) no prompt, trava contextual `LE`/`QEE` (exigindo pergunta pareada) e bateria adversarial offline em `web/test_llm.py` (`7` testes).
- Integradas as 14 obras de apoio (`OP`, `QEE`, `RE-1858`–`RE-1869`) em `web/crivo.py` (incluindo filtro `RE` agregado e correspondência `V01–V20`) e na UI (`web/static/index.html`, `web/static/app.js`, `web/static/styles.css`), além de testes ampliados em `ferramentas/test_compilar.py` (`12` testes) e `web/test_api.py` (`7` testes).
- Registrado em `docs/decisoes.md` e `README.md` o bloqueio externo observado no `.env` local (chave não-`AIza...` com `gemini-4-hydrogen` retornando `HTTP 401 ACCESS_TOKEN_TYPE_UNSUPPORTED` na API AI Studio), mantendo a bateria live pendente de credencial válida (sem expor valores/tokens).
- Base validada e compilada com `python3 ferramentas/verificar.py --estrito --index` (**0 erros e 0 avisos**, `418` nós, `421` arestas de conhecimento, `20` verificações, `45.525` blocos) e `python3 ferramentas/compilar.py` (`build/crivarium.db` com `68.044,0 KB`, `PRAGMA integrity_check = ok`, `PRAGMA foreign_key_check = []`; `build/grafo.json` com `311,7 KB`; `1.657` arestas compiladas). Suíte completa **35/35 testes passando** (`21/21` em `ferramentas/`, `14/14` em `web/`) e `node --check web/static/app.js` **OK**.

## 2026-12-22 (Polimento S7 — `REV-001`–`REV-010` e bateria LLM live)

- **Camada 0 (`extrair_apoio.py` e `extrair_re.py`):** estendida `OP_PERGUNTA_RE` para `Pergunta` / `Pergunta (...)`, garantida a marcação da pergunta precedente nas comunicações de `OP` (`resp_sem_perg = 0` em `OP`, `QEE` e `LE`), removida a condição morta `and False` em `extrair_apoio.py` e corrigida a deshifenização de quebras com hífen repetido (`"- -"` → `"-"`), com reextração completa de `OP`, `QEE` e `RE-1858`–`RE-1869` (`0` ocorrências residuais de `"- -"`, `0` anomalias nos 14 `relatorio.txt`, `45.525` blocos preservados; `fontes/LE/` e `fontes/CI/` intocados).
- **Motor LLM, Crivo e UI (`web/llm.py`, `web/crivo.py`, `web/static/app.js`):** incluída `OP` em `OBRAS_PERGUNTA_OBRIGATORIA`; exigido `AND ordem < ?` estritamente no fallback de `_bloco_resposta_tem_pergunta`; normalizados prefixos `google/` e `models/` e enviado `x-goog-api-key` no header HTTP Gemini (sem `?key=` na URL); corrigido `_diagnosticar_erro_http` para emitir `ACCESS_TOKEN_TYPE_UNSUPPORTED` apenas quando presente no corpo HTTP e atualizar a orientação para chaves `AQ.` de conta de serviço e modelos `gemini-3.5-flash-lite` / `gemini-4-hydrogen`; explicitado `blocos_relacionados_grafo = []` em `buscar_avancada(..., obra="RE")`; esclarecida a `nota_transparencia` do modo `llm_aterrado` (universo FTS5 vs. top-N enviado ao prompt); atualizados `web/static/app.js` (`!["pergunta", "subpergunta"].includes(bl.tipo)`) e `V15`/`V20` (`blocos_citados` por átomo com pergunta+resposta pareadas).
- **Bateria LLM live (2026-12-22):** validada autenticação `HTTP 200` em `generativelanguage.googleapis.com` (`50` modelos disponíveis) com chave `AQ.` vinculada a conta de serviço; registrado `HTTP 404` de `gemini-2.5-flash` (*"no longer available to new users"*, recomendando `gemini-3.5-flash-lite`); validado `passar_pelo_crivo(..., modo="llm")` contra `build/crivarium.db` em 3 afirmações inéditas (perdão/vingança → `INCOMPATIVEL_DIRETO` `1,76s`; animais → `INCOMPATIVEL_DIRETO` `1,74s`; previsão de IA 2030 → `NAO_ABORDADO` `1,44s` sem alucinação) e em `gemini-4-hydrogen` (`8,01s`). Suíte offline ampliada para **36/36 testes passando** (`21/21` em `ferramentas/`, `15/15` em `web/`).

## 2026-12-22 (Renomeação para EspiritAI e novo lema da home)

- Atualizada a identidade do projeto e do aplicativo web de **Crivarium** para **EspiritAI** em `web/static/`, `web/`, `ferramentas/`, `.env.example`, `README.md`, `docs/decisoes.md`, `conhecimento/` e `verificacoes/` (substituindo `crivarium.sh` por `espiritai.sh` e o banco compilado para `build/espiritai.db`, mantendo fallback legado para variáveis `CRIVARIUM_LLM_*`).
- Alterado o subtítulo da home (`web/static/index.html` e `web/static/manifest.json`) para a máxima de Allan Kardec sobre estudo e aprendizado da fé raciocinada (`ESE`, cap. XIX, item 7): *"Para crer, não basta ver; é preciso, sobretudo, compreender."*

## 2026-12-23 (Ingestão de Nível 2 — *A Caminho da Luz* / Emmanuel)

- Extraída deterministicamente a obra complementar **`ACL` (*A Caminho da Luz*, Emmanuel / Francisco Cândido Xavier, FEB 22ª ed.)** via `ferramentas/extrair_acl.py` para `fontes/ACL/` (`nivel: 2`, **25 capítulos**, **167 seções**, **4 textos auxiliares**, **4 rodapés**, **608 blocos literais**, **0 anomalias**; PDF movido para `fontes/pdf/complementares/acaminhodaluz.pdf`, ignorado pelo git).
- Adicionada a voz `mensagem_mediunica` em `ferramentas/verificar.py` e `conhecimento/regras.md` para distinguir comunicações mediúnicas de Nível 2 das respostas sancionadas pelo CUEE (`espiritos`).
- Criados `2` conceitos (`C-EXILIO-PLANETARIO`, `C-GOVERNADOR-PLANETARIO`), `13` proposições literais de Nível 2 (`P-ACL-C01-S01-A`, `P-ACL-C01-S04-A`, `P-ACL-C01-S06-A`, `P-ACL-C02-S07-A`, `P-ACL-C03-S02-A`, `P-ACL-C03-S03-A`, `P-ACL-C03-S06-A`, `P-ACL-C03-S07-A`, `P-ACL-C09-S01-A`, `P-ACL-C09-S04-A`, `P-ACL-C23-S03-A`, `P-ACL-C24-S05-A`, `P-ACL-C24-S07-A`) com arestas `detalha`/`confirma`/`tensao` (`M-HIERARQUIA` e `M-CIENCIA`), e `3` teoremas condicionais formais:
  - **`T9`** — compatibilidade entre exílio planetário e não retrogradação (`P-LE-0118-A`, `P-LE-0176-A` + `P-ACL-C03-S02-A`, `P-ACL-C03-S07-A`);
  - **`T10`** — preservação e transferência de impulso intelectual/técnico em migrações para mundos primitivos;
  - **`T11`** — simetria do critério de transição planetária por afinidade moral.
- Integrada `ACL` (Nível 2) em `web/crivo.py` (`ORDEM_OBRAS`, fronteira Nível 2 ativa), `web/llm.py` (hierarquia explícita no prompt) e `web/static/` (chip `ACL (N2)`, badge `Nível 2 · Obra complementar` e pill dinâmica `N1 + N2 · 20 obras`).
- Base validada com `python3 ferramentas/verificar.py --estrito --index` (**0 erros, 0 avisos**; `436` nós, `456` arestas de conhecimento, `46.133` blocos, `20` obras) e compilada em `build/espiritai.db` (`69.056,0 KB`) e `build/grafo.json` (`330,8 KB`).

## 2026-12-23 (A Sinfonia das Moradas — `S1`–`S6`: proposições cosmológicas N1, aba Cosmos 3D e pipeline MP4)

- **Camadas 1–3 (`S1`):** formalizadas `6` proposições cosmológicas de Nível 1 com citações literais verificadas contra a Camada 0 (`P-LE-0080-A`, `P-LE-0178-A`, `P-LE-0233-A`, `P-AG-C06-0015-A`, `P-AG-C11-0043-A`, `P-ESE-C03-0019-A`), ampliando `suporte` em `PR-CRIACAO-LEIS-NATURAIS` (`+P-LE-0080-A`, `+P-AG-C06-0015-A`) e `PR-PLURALIDADE-MUNDOS` (`+P-LE-0178-A`, `+P-LE-0233-A`, `+P-AG-C11-0043-A`, `+P-ESE-C03-0019-A`), com testes dedicados em `ferramentas/test_cosmos_conhecimento.py`.
- **Roteiro, áudio e render (`S2`–`S5`):** criados `video/roteiro_canone.json` (`7` atos, `270s`, `8` escalas), `video/gerar_audio.py` (trilha orquestral/espacial `CC0-1.0` `48 kHz` estéreo + narração `pt-BR` offline via `libespeak-ng` + 3 `.srt`), `web/static/cosmos_engine.js` (WebGL2 `#version 300 es` com HDR Bloom e fallback Canvas 2D), `web/static/cosmos_audio.js`, `web/static/cosmos_prefs.js`, endpoints `/api/cosmos/*` e aba `#cosmos` em `web/`, além do renderizador determinístico `video/renderizar.py` (ANGLE EGL `renderD128` com fallback SwiftShader, correção `tkhd` `track_enabled` para `disposition.default == 0` nas legendas `mov_text` no FFmpeg 8.0.1 e escrita atômica `.part.mp4`).
- **Consolidação documental e QA (`S6`):** atualizado `ferramentas/test_compilar.py` (`436` → `442` nós), regenerado `conhecimento/index.md` via `python3 ferramentas/verificar.py --estrito --index` (**0 erros, 0 avisos**; `442` nós, `462` arestas de conhecimento: `depends_on=35`, `suporte=270`, `relacoes=157`; `20` obras, `46.133` blocos) e recompilados `build/espiritai.db` (`69.096,0 KB`) e `build/grafo.json` (`336,4 KB`, `1.780` arestas). Documentadas a aba `#cosmos`, a ADR-001 e as medições de `S5` em `README.md` e `docs/decisoes.md`.
