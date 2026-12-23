# EspiritAI — Decisões arquiteturais e direção do projeto

**Nome do projeto / aplicativo:** **EspiritAI** *(anteriormente Crivarium — estudo racional e acervo estruturado da Doutrina Espírita)*.

Registro das decisões tomadas em **2026-12-22** sobre identidade, escopo, fontes,
traduções, modelagem em camadas e evolução futura para aplicativo web e mobile.

---

## 1. Cânone e hierarquia de fontes

O objetivo do projeto é estruturar o conhecimento da Doutrina Espírita para
permitir a **checagem lógica, racional e auditável de coerência** de textos,
obras, notícias e afirmações externas.

Para evitar conflitos implícitos ao acrescentar novas obras, a base adota
níveis explícitos de autoridade:

| Nível | Escopo | Papel na checagem |
|---|---|---|
| **Nível 1 — Núcleo normativo (Codificação)** | As 5 obras básicas de Allan Kardec: *O Livro dos Espíritos* (LE), *O Livro dos Médiuns* (LM), *O Evangelho segundo o Espiritismo* (ESE), *O Céu e o Inferno* (CI) e *A Gênese* (AG). (Apoio histórico do Codificador: `OP`, `QEE` e `RE-1858`–`RE-1869`, já incorporadas como Nível 1 complementar.) | Referência principal para decidir coerência com os princípios consolidados da doutrina (o apoio complementar ilustra e contextualiza sem revogar o Pentateuco). |
| **Nível 2 — Obras complementares** | Obras psicografadas por Francisco Cândido Xavier atribuídas a **Emmanuel** e **André Luiz** (a incorporar após o Pentateuco). | Enriquecem e detalham o núcleo, sempre ligadas às proposições de Kardec por arestas tipadas (`confirma`, `detalha`, `tensao`, `contradiz`). Nunca revogam silenciosamente um princípio do Nível 1. |
| **Meta-princípios de arbitragem** | Critérios definidos pelo próprio Kardec: Controle Universal do Ensino dos Espíritos (ESE, Introd., II), fé raciocinada (ESE, cap. XIX) e progressividade diante da Ciência (AG, cap. I, item 55). | Regem conflitos entre fontes e impedem dogmatismo diante de questões empíricas. |

---

## 2. Traduções de referência (chancela FEB)

A pesquisa sobre as traduções publicadas pela **Federação Espírita Brasileira (FEB)**
mostra dois padrões oficiais:

1. **Tradução clássica da FEB (histórica, mais difundida por décadas):**
   - **Luiz Olímpio Guillon Ribeiro:** *O Livro dos Espíritos*, *O Livro dos Médiuns*, *O Evangelho segundo o Espiritismo*, *A Gênese* (e *Obras Póstumas*).
   - **Manuel Justiniano Quintão:** *O Céu e o Inferno*.
2. **Nova tradução oficial da FEB (projeto iniciado em 2006/2007):**
   - **Evandro Noleto Bezerra:** traduziu todo o Pentateuco (e a *Revista Espírita*) para a FEB Editora, em português contemporâneo e revisado com base em edições francesas raras.

### Diretriz adotada

- **Chave canônica estável:** toda referência usa a numeração canônica da obra (ex.: `LE-q0013`, `LM-cap19-item223`, `ESE-cap19-item7`), que é independente de tradução ou paginação de PDF.
- **Metadados obrigatórios em `fonte.json`:** cada obra extraída registra tradutor, editora, edição-base francesa e SHA-256 do PDF.
- **Situação atual:** todo o acervo oficial de Allan Kardec disponibilizado gratuitamente pela **FEB** (`febnet.org.br`) foi baixado e catalogado via `python3 ferramentas/baixar_fontes.py` em `fontes/catalogo.json` (20 PDFs oficiais com texto nativo selecionável e SHA-256 verificado):
  - **Pentateuco (Edições Históricas oficiais da FEB):** *O Livro dos Espíritos* (`fontes/LE/`, mantido na tradução de Guillon Ribeiro, 338 p.), *O Livro dos Médiuns* (Guillon Ribeiro, 81ª ed.), *O Evangelho segundo o Espiritismo* (Guillon Ribeiro, 131ª ed.), *O Céu e o Inferno* (Manuel Quintão, 61ª ed.) e *A Gênese* (Guillon Ribeiro, 53ª ed.).
  - **Apoio do Codificador (FEB — já extraídos na Camada 0):** *Obras Póstumas* (`OP`, Guillon Ribeiro, 41ª ed., `1.660` blocos), *O que é o Espiritismo* (`QEE`, Redação de *Reformador* 1884, 56ª ed., `1.371` blocos) e *Revista Espírita* (`RE-1858`–`RE-1869`, 12 volumes na tradução de **Evandro Noleto Bezerra**, `30.819` blocos em granularidade por artigo/fascículo).
  - **Decisão conservadora sobre `fontes/LE/`:** o texto atual de `fontes/LE/` (Guillon Ribeiro, 338 p.) foi preservado intacto nesta expansão para não quebrar a correspondência literal das proposições e dos casos `V01–V20` já auditados; uma eventual reextração a partir do PDF FEB 2026 (528 p.) fica reservada para migração futura com diff controlado.
  - *(Nota: os links antigos de 2012 em `filosofiaespirita.org/downloads/` retornaram HTTP 404, por isso adotamos diretamente o portal oficial da FEB `febnet.org.br`.)*
- **Atenção especial para *A Gênese*:** há controvérsia conhecida entre a 1ª–4ª edições francesas (1868) e a 5ª edição francesa (1872, póstuma, tradicionalmente usada pela FEB). Quando *A Gênese* entrar, registraremos explicitamente qual edição-base foi usada e eventuais trechos divergentes.
- **Original em francês:** não será incorporado por enquanto; o esquema permitirá adicionar `citacao_fr` no futuro sem alterações estruturais.

---

## 3. Arquitetura em camadas e papel dos teoremas

A base evolui de um sistema puramente dedutivo para uma **arquitetura em camadas**
voltada à checagem de coerência:

| Camada | Local | Conteúdo | Papel |
|---|---|---|---|
| **0. Fontes literais** | `fontes/<OBRA>/` | Texto integral por questão/item (`.md` + `.jsonl` + `estrutura.json`), extraído deterministicamente | Garante citações literais exatas e distinção de voz (Espíritos vs. Kardec) |
| **1. Proposições** | `conhecimento/proposicoes/` *(a migrar na Fase 2)* | Afirmações atômicas com `enunciado`, `citacao`, `fonte`, `voz`, `modalidade` e `conceitos` | Registra fielmente tudo o que a obra afirma — **mesmo quando derivável** |
| **2. Conceitos** | `conhecimento/conceitos/` *(Fase 2)* | Glossário controlado, sinônimos e termos frequentemente confundidos (ex.: carma, metempsicose, possessão) | Base de busca e desambiguação |
| **3. Princípios consolidados** | `conhecimento/principios/` *(Fase 2)* | Síntese entre questões e obras, com `suporte` e `incompativel_com` | Primeiro alvo consultado na checagem de coerência |
| **4. Derivações (teoremas)** | `conhecimento/teoremas/` | Provas formais (`proof`) | **Camada complementar**, usada para consequências não declaradas explicitamente pelo texto |
| **5. Casos de verificação** | `verificacoes/` *(Fase 1)* | Análises de afirmações e textos externos com vereditos padronizados | Servem de documentação viva e testes de regressão da base |

### Categorias de veredito para checagem de coerência

- `COMPATIVEL` — decorre ou harmoniza-se com os princípios consolidados.
- `INCOMPATIVEL_DIRETO` — nega diretamente proposição categórica (com citação literal).
- `INCOMPATIVEL_DERIVADO` — nega consequência lógica (explicitar cadeia e premissas de ponte).
- `TENSAO` — depende de interpretação, modalidade não categórica ou divergência entre fontes.
- `NAO_ABORDADO` — silêncio da doutrina ou tema declarado incognoscível.
- `FORA_DO_ESCOPO` — questão empírica/factual que a doutrina não arbitra.

---

## 4. Direção de produto: Aplicativo Web (e futuro Mobile)

A estrutura escolhida já nasce pronta para alimentar um **aplicativo web** (PWA
responsivo) e, mais adiante, um **aplicativo mobile**, mantendo o repositório
git como **fonte única de verdade** auditável:

```
Repositório git (Markdown + YAML + JSONL)
        │
        ▼  [script de compilação determinístico]
Artefato compilado (SQLite FTS5 + grafo JSON + embeddings opcionais)
        │
        ▼
API / Backend (busca lexical + semântica, travessia de grafo, motor de checagem com LLM)
        │
        ├──► App Web (PWA responsivo: explorador + grafo + analisador crítico de textos)
        └──► App Mobile futuro (compartilha a mesma API e os mesmos contratos de dados)
```

### Princípios para o aplicativo e estratégia de banco de dados (Open Source)

1. **Separação entre curadoria e produto:** o conhecimento continua editável e revisável em git (Markdown/YAML); o app lê apenas o índice compilado.
2. **Modelo relacional híbrido (Relacional + JSON/JSONB):** colunas tipadas para filtros, chaves estrangeiras e grafo (`obras`, `unidades`, `blocos`, `nos`, `arestas`, `verificacoes`) + coluna `dados_json` para os campos específicos de cada tipo de nó.
3. **Banco em dois tempos (100% Open Source):**
   - **Agora + App Mobile offline:** **`SQLite + FTS5`** (`build/espiritai.db`) e `build/grafo.json`, gerados deterministicamente por `python3 ferramentas/compilar.py` após validação estrita.
   - **Produção Web (usuários, histórico e busca semântica):** o mesmo modelo SQL sobe para **PostgreSQL + FTS português + `JSONB` + `pgvector`**, mantendo o pacote SQLite como base offline do mobile.
4. **Transparência total no veredito:** toda análise exibida na interface aponta frase analisada → princípio/proposição → citação literal da obra (com `bloco_id` e voz) → passo lógico.
5. **Regras de UX segura na apresentação de resultados (CLI, Web e Mobile):**
   - **Nunca exibir uma `resposta` sem a sua `pergunta` (ou `subpergunta`) original:** em obras de perguntas e respostas como o LE, um recorte iniciado por *"Sim..."* ou *"Não..."* de outra questão pode parecer resposta à frase digitada pelo usuário.
   - **Separar visualmente busca lexical de análise de veredito:** resultados de busca por palavras-chave devem ser rotulados como ocorrências textuais, não como veredito.
   - **Destacar explicitamente o motivo do casamento:** quando a consulta casar com uma tese registrada em `incompativel_com`, exibi-la no topo com alerta claro e expandir a proposição/bloco literal de suporte.
   - **Evitar ruído de fallback `OR` fraco:** não listar casos de verificação não relacionados só porque compartilham uma palavra genérica (como "Deus").
6. **JSONL desde a Camada 0:** cada obra já gera `*.jsonl`, eliminando retrabalho na hora de indexar no banco do aplicativo.

---

## 5. Próximos passos

- [x] **Fase 0:** versionar em git e extrair *O Livro dos Espíritos* integralmente (`fontes/LE/`).
- [x] **Fase 1:** piloto de verificação com 8 afirmações reais em `verificacoes/piloto/` (validou a decomposição em afirmações atômicas, citação por `bloco_id`, glossário com termos populares e separação entre `NAO_ABORDADO` e `cobertura_completa: false`).
- [x] **Fase 2:** formalizado o esquema v2 em `conhecimento/regras.md`, criados os 5 meta-princípios fundacionais (`M-HIERARQUIA`, `M-CUEE`, `M-FE-RACIOCINADA`, `M-CIENCIA`, `M-ANTI-ALUCINACAO`) e estendido `ferramentas/verificar.py` (com suíte de testes em `ferramentas/test_verificar.py`) para validar todas as camadas, fidelidade literal e trava anti-alucinação.
- [x] **Fase 3:** migrados todos os 46 nós legados da Parte 1 para o esquema v2 (`27` Proposições literais, `10` Conceitos, `6` Princípios consolidados, `20` axiomas `R*` legados revogados com rastreabilidade, `M2` desdobrado, `T8` corrigido com `P-LE-P1C04-A`, `O1`/`O2`/`E5`/`E6` reclassificados) — `verificar.py --estrito` passa com **0 erros e 0 avisos**.
- [x] **Fase 3.5 (Compilador, motor de busca e Design System):** implementado `ferramentas/compilar.py` (`build/crivarium.db` em SQLite FTS5 + `build/grafo.json`), `ferramentas/buscar.py` (busca BM25 com expansão por grafo de conceitos, inspeção de nós/blocos e análise de impacto via CTE recursiva SQL), testes (`16/16` passando) e Design System + 4 telas Web/Mobile exportados do Google Stitch em `design/stitch/`.
- [x] **Fase 4a (Camada 0 do Pentateuco):** extraídas integralmente `LM`, `ESE`, `CI` e `AG` a partir dos PDFs oficiais da FEB via `ferramentas/extrair_pentateuco.py` (`11.675` blocos totais somando `LE`, **0 anomalias**); enriquecidos `M-CUEE`, `M-FE-RACIOCINADA` e `M-CIENCIA`; promovido `V06` para `INCOMPATIVEL_DIRETO` (`cobertura_completa: true`).
- [x] **Fase 4b — Onda 1 (núcleo estruturante do Pentateuco):** adicionados `12` Conceitos (`termos_populares`), `46` Proposições literais (`LE` P2–P4, `LM`, `ESE`, `CI`, `AG`) e `11` Princípios consolidados (além de ampliar `PR-PLURALIDADE-MUNDOS`), levando a base a `163` nós e `524` arestas compiladas — `verificar.py --estrito` passa com **0 erros e 0 avisos**.
- [x] **Fase 4b — Onda 2 (obsessão, anamnese, aflições, prece, passe, vida, sociedade, milagres e escala espírita):** adicionados `13` Conceitos (incluindo `C-POSSESSAO` e `C-EUTANASIA`, esta com ressalva terminológica), `75` Proposições literais e `10` Princípios consolidados, levando a base a `261` nós e `943` arestas compiladas — `verificar.py --estrito` passa com **0 erros e 0 avisos**.
- [x] **Fase 4b — Onda 3 (anjos e demônios, anjo da guarda, pena de morte, guerra/legítima defesa, casamento/igualdade/divórcio, família, sono/sonhos, fatalidade, trabalho, superstições e futuro/adivinhação):** adicionados `13` Conceitos, `60` Proposições literais (`LE`, `LM`, `ESE`, `CI`, `AG`) e `11` Princípios consolidados, levando a base a `345` nós e `1.297` arestas compiladas — `verificar.py --estrito` passa com **0 erros e 0 avisos**.
- [x] **Fase 4b — Onda 4 (lacunas do Pentateuco: perdão/reconciliação, indulgência/maledicência, amor aos inimigos, orgulho/humildade, egoísmo, caridade material e moral, animais/princípio inteligente e pluralidade dos mundos em `ESE`/`AG`):** adicionados `8` Conceitos, `58` Proposições literais e `7` Princípios consolidados (além da ampliação de `PR-PLURALIDADE-MUNDOS`), levando a base a `418` nós e `421` arestas de conhecimento (`1.657` arestas compiladas) — `verificar.py --estrito` passa com **0 erros e 0 avisos**.
- [x] **Fase 4a (extensão) — Camada 0 de apoio do Codificador (`OP`, `QEE` e `RE-1858`–`RE-1869`):** criados os extratores determinísticos `ferramentas/extrair_apoio.py` e `ferramentas/extrair_re.py` (granularidade enxuta por artigo/fascículo); extraídos `OP` (`223` unidades, `1.660` blocos), `QEE` (`265` unidades, `1.371` blocos) e `RE-1858`–`RE-1869` (`1.060` artigos/unidades principais + `1.567` textos auxiliares/rodapés, `30.819` blocos), totalizando `19` obras, `6.282` unidades e `45.525` blocos literais com **0 anomalias** (preservando `fontes/LE/` intacto).
- [x] **Fase 5 — MVP Web (local-first, zero dependências externas):** implementado `web/servidor.py` (API REST sobre `build/crivarium.db` reaproveitando `ferramentas/buscar.py`), `web/crivo.py` (triagem transparente distinguindo caso auditado da Camada 5 de busca lexical/grafo), interface editorial em `web/static/` fiel ao Design System `design/stitch/` (**Passar pelo Crivo**, **Explorar & Buscar**, **Grafo de Princípios** com análise de impacto CTE recursiva e drawer mobile responsivo) e suíte `web/test_api.py`.
- [x] **Fase 5b — Motor LLM opcional, trava anti-alucinação e UX guiada:** implementado `web/llm.py` (suporte opcional a OpenAI-compatível/Ollama, Anthropic e Gemini com validação estrita de `bloco_id`/`no_id` contra o SQLite segundo `M-ANTI-ALUCINACAO`), endpoint `GET /api/llm/status`, `.env.example`, script de inicialização em 1 comando (`./espiritai.sh`), guia rápido/onboarding de 3 passos dentro do app, correção de `[hidden]` e autoabertura indevida do drawer, layout em sub-linhas no grafo SVG e validação visual em navegador real.
- [x] **Camada 5 (`V01`–`V20`), robustez LLM, polimento (`REV-001`–`REV-010`) e integração multi-obra:** revisados `V01–V08` com cruzamento multi-obra (`LE`, `LM`, `ESE`, `CI`, `AG`, `OP`, `QEE`) e criados `V09–V20` (`20` casos auditados cobrindo obsessão/possessão, aborto, eutanásia, anjos/demônios, pena de morte, casamento/divórcio, fatalidade, superstições/talismãs, adivinhação/futuro, prece, passe/magnetismo e desigualdade/propriedade); endurecido `web/llm.py` (envio de chave Gemini no header `x-goog-api-key`, normalização de prefixos `google/` e `models/`, diagnóstico sanitizado de HTTP 401/403/404/429, hierarquia explícita Pentateuco vs. apoio no prompt, trava contextual `LE`/`QEE`/`OP` e testes adversariais offline) e integrados `OP`, `QEE` e `RE-*` em `web/crivo.py` e `web/static/`, com `36/36` testes passando (`21/21` em `ferramentas/` + `15/15` em `web/test_api.py` e `web/test_llm.py`) e `node --check web/static/app.js` OK.
- [x] **Bateria LLM live (validada em 2026-12-22):** confirmada autenticação com `HTTP 200` em `generativelanguage.googleapis.com` (`50` modelos disponíveis) usando chave `AQ.` vinculada a conta de serviço (novo padrão obrigatório do Google Cloud/AI Studio) via header `x-goog-api-key`. `gemini-2.5-flash` retornou `HTTP 404` (*"no longer available to new users"*) recomendando `gemini-3.5-flash-lite`. Bateria real em `passar_pelo_crivo(..., modo="llm")` contra `build/crivarium.db` validou 3 afirmações inéditas (perdão/vingança → `INCOMPATIVEL_DIRETO` `1,76s`; animais → `INCOMPATIVEL_DIRETO` `1,74s`; previsão de IA 2030 → `NAO_ABORDADO` `1,44s` sem alucinação), além de `gemini-4-hydrogen` validado em `8,01s` (sem versionar ou expor segredos de `.env`).
- [x] **Ingestão de Nível 2 — *A Caminho da Luz* (`ACL`) e expansão cosmológica (`S1`):** extraída `fontes/ACL/` (`608` blocos, `nivel: 2`, voz `mensagem_mediunica`, `2` conceitos, `13` proposições e teoremas `T9`–`T11`) e formalizadas `6` proposições cosmológicas de Nível 1 (`P-LE-0080-A`, `P-LE-0178-A`, `P-LE-0233-A`, `P-AG-C06-0015-A`, `P-AG-C11-0043-A`, `P-ESE-C03-0019-A`), consolidando `20` obras, `46.133` blocos e `442` nós (`462` arestas de conhecimento, `0` erros / `0` avisos).
- [x] **A Sinfonia das Moradas (`#cosmos` e pipeline MP4 — `ADR-001`):** entregue motor WebGL2 `#version 300 es` zero-dependência (`web/static/cosmos_engine.js`), áudio orquestral/espacial `CC0-1.0` + narração `pt-BR` offline (`libespeak-ng`), aba interativa `#cosmos` com os 4 toggles, endpoints `/api/cosmos/*` e renderizador determinístico `video/renderizar.py` com descoberta EGL/SwiftShader e correção `tkhd` para legendas `mov_text` (ver Seção 6).
- [ ] **Fase 4b — Ondas seguintes e migração controlada de `LE`:** aprofundar Proposições/Conceitos por capítulo em `LE` P2–P4, `LM`, `ESE`, `CI`, `AG` e obras de apoio (`OP`, `QEE`, `RE-*`), e executar migração controlada futura de `fontes/LE/` (Guillon Ribeiro, 338 p.) para a edição FEB 2026 (528 p.) com verificação completa de todas as citações.
- [ ] **Fase 5c — Produção e escala (próxima etapa):** migrar índice para PostgreSQL + `JSONB` + `pgvector` para busca semântica e empacotar o app mobile offline com `build/espiritai.db`.

---

## 6. ADR-001 — Motor WebGL2 determinístico zero-dependência e entrega dupla (Web `#cosmos` + MP4 multi-faixa)

Registrada em **2026-12-23** para a iniciativa *A Sinfonia das Moradas* (`270s`, `7` atos, `8` escalas astronômicas):

### Decisão arquitetural

1. **Fonte única de verdade visual e doutrinária:** o manifesto `video/roteiro_canone.json` alimenta simultaneamente a aba interativa `#cosmos` (via `GET /api/cosmos/roteiro`), a síntese de áudio/legendas (`video/gerar_audio.py`) e o renderizador offline (`video/renderizar.py`). Todas as referências `N1` e `N2` são segregadas explicitamente (`M-HIERARQUIA`) e o Ato VI sinaliza a hierarquia cósmica fractal como *Síntese Cosmológica (`M-CIENCIA`)*.
2. **Motor WebGL2 `#version 300 es` zero-dependência (`web/static/cosmos_engine.js`):** ES Module puro com HDR Bloom em ping-pong FBO, nebulosas volumétricas FBM 3D, atmosfera planetária evolutiva, partículas graduadas pela Escala Espírita, fluxos migratórios e missionários em curvas contínuas, zoom exponencial em 8 escalas até Laniakea/Teia Cósmica, fallback automático Canvas 2D na Web e modo determinístico `?cosmos_render=1` (`window.__cosmosRenderFrame(t)`).
3. **Síntese sonora `CC0-1.0` 100% offline e sem amostras de terceiros:**
   - Offline (`video/gerar_audio.py`): Python stdlib (`math`, `array`, `struct`, `wave`) sintetizando trilha orquestral/espacial em `48 kHz` estéreo (Ré Lídio / Ré Maior com modulação expressiva no Ato III e reverb catedralício FDN), exportação `.m4a` (`aac 192k`) e 3 arquivos `.srt` (`poética`, `n1`, `completa`). A narração `pt-BR` offline via `espeak-ng` / `libespeak-ng` (`ctypes`, com *ducking* `-7 dB`) está **temporariamente desabilitada por padrão**, disponível apenas com `--com-narracao` enquanto buscamos uma voz de melhor qualidade.
   - Web (`web/static/cosmos_audio.js`): prioriza as faixas pré-renderizadas servidas por `/api/cosmos/midia/<recurso>` com fallback procedural via `Web Audio API`. O toggle de narração e o fallback `speechSynthesis` estão **desabilitados** (`COSMOS_NARRATION_ENABLED = false` em `web/static/cosmos_prefs.js`), com preferência forçada para `false` e sem carregar a trilha narrada; o código permanece preservado para reativação futura.
4. **Renderização determinística Chromium CDP → FFmpeg sem pacotes npm/pip:** `video/renderizar.py` dirige o Chromium headless via `WebSocket` nativo do Node.js v24 e transmite quadros JPEG diretamente via pipe (`image2pipe`) ao `FFmpeg 8.0.1`, gravando atomicamente em `<stem>.part.mp4` → `os.replace` e validando as 5 streams resultantes com `ffprobe` (vídeo H.264 + 1 áudio orquestral + 3 legendas; a narração fica fora enquanto `INCLUIR_TRILHA_NARRADA = False`).
   - **Aceleração GPU e fallback (`--gl-backend auto|egl|swiftshader`):** no modo `auto`, verifica `/dev/dri/renderD*` e tenta primeiro `--use-gl=angle --use-angle=gl-egl` (aceleração hardware via Intel ADL-N EGL); caso indisponível ou falhe, recua automaticamente para `--use-gl=angle --use-angle=swiftshader`.
   - **Correção `tkhd` `track_enabled` no FFmpeg 8.0.1:** o muxer MP4 (`movenc`) do FFmpeg 8.0.1 força o bit `MOV_TRACK_ENABLED` (`0x01`) na primeira trilha `mov_text` mesmo com `-disposition:s:0 0`. `_desativar_default_legendas_mp4()` limpa esse bit *in-place* (preservando `0x02` `in_movie`) nas trilhas `sbtl`/`text` sem reencodar nem realocar o arquivo, garantindo `disposition.default == 0` em todas as 3 trilhas de legenda *soft* (enquanto apenas o áudio 0 orquestral permanece `default == 1`).

### Alternativas descartadas

- **Blender headless (`bpy`):** não instalado no host; volumetria e milhares de partículas emissivas em 16.200 quadros seriam inviáveis sem CUDA/OptiX e não seriam reutilizáveis na aba web `#cosmos`.
- **Remotion + React + Three.js com bundler:** exigiria centenas de pacotes npm e quebraria o princípio zero-build de `web/static/`.

### Medições reais em `S5` (filme completo `270s`)

- **Host:** 4 CPUs, 14 GB RAM, GPU integrada Intel Alder Lake-N UHD Graphics (`/dev/dri/renderD128`), `FFmpeg 8.0.1`, `Node.js v24.14.0`, `Python 3.14.4`.
- **`preview` (`1280x720 @ 30fps`, `8.100` quadros, `231 MB`):** concluído em **`442,68s` (`7m22s`)** via Intel ADL-N EGL a **`18,3 fps` (`~54,6 ms/frame`)**.
- **`master` (`1920x1080 @ 60fps`, `16.200` quadros):** tempo estimado em **`~22 min`** via EGL / **`~3h07m`** via SwiftShader CPU.

### Governança e segurança

- Artefatos gerados (`*.wav`, `*.m4a`, `*.mp4`, `*.srt`) ficam exclusivamente em `build/video/` (coberto pelo `.gitignore`).
- `/api/cosmos/midia/<recurso>` aceita apenas lista fechada (`trilha_orquestral`, `trilha_narrada`, `video`) com suporte a `Range: bytes=...` (`206 Partial Content`) e zero travessia de diretório.
