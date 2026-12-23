# EspiritAI — Base estruturada e fé raciocinada da Doutrina Espírita

**EspiritAI** é uma base de conhecimento auditável e legível por humanos e
modelos de linguagem sobre a Doutrina Espírita (iniciando pelo Pentateuco de
Allan Kardec e evoluindo para obras complementares), projetada para permitir a
**checagem lógica, racional e fundamentada em citações literais** de textos,
notícias, obras e afirmações externas.

O projeto combina:
- **Camada 0 (`fontes/`):** texto integral extraído deterministicamente, com IDs estáveis por questão e por parágrafo (`bloco_id`).
- **Camadas 1–4 (`conhecimento/`):** proposições com citação literal, glossário de conceitos, princípios consolidados, meta-princípios de arbitragem e teoremas dedutivos.
- **Camada 5 (`verificacoes/`):** relatórios padronizados de verificação que também servem como suíte de testes de regressão.

Decisões de arquitetura, cânone, traduções FEB e direção do aplicativo web/mobile: [`docs/decisoes.md`](docs/decisoes.md).
Especificação completa do esquema: [`conhecimento/regras.md`](conhecimento/regras.md).
Histórico de versões e notas de release: [`CHANGELOG.md`](CHANGELOG.md) · [`Releases`](https://github.com/joaovic/espiritai/releases).

---

## 1. O que significa "provar" aqui

- **Axioma** (`Axioma`): proposição assumida, não provada. Pode ser revogada, nunca editada em silêncio.
- **Premissa** (`Premissa`): axioma de ponte empírico/observacional (ex.: "o Universo existe e é efeito").
- **Definição** (`Definicao`): convenção de linguagem, não tese sobre a realidade.
- **Teorema** (`Teorema`): proposição derivada de axiomas, premissas, definições ou teoremas anteriores.
- **Meta** (`Meta`): afirmação sobre o sistema (limites, questões em aberto), não sobre o mundo.

"Provado" significa **válido relativamente aos axiomas aceitos** — nunca
"verdadeiro na realidade". O bundle deve manter essa distinção explícita.

Os "axiomas" vindos do texto de Kardec são chamados **axiomas de revelação**
(`R*`) e são assumidos por hipótese de trabalho. Os princípios lógicos gerais
são **axiomas estruturais** (`E*`).

---

## 2. Fontes (Camada 0 — Pentateuco e Apoio do Codificador)

As cinco obras básicas do Pentateuco e as 14 obras de apoio histórico de Allan Kardec já estão extraídas deterministicamente em `fontes/<OBRA>/` (**19 obras**, **6.282 unidades**, **45.525 blocos literais**), com IDs canônicos estáveis, JSONL, Markdown e relatórios de auditoria (**0 anomalias**):

### Núcleo normativo — Pentateuco Espírita (`11.675 blocos`)

- **`fontes/LE/` — *O Livro dos Espíritos*** (`python3 ferramentas/extrair_le.py`):
  - PDF de origem: `fontes/pdf/O Livro dos Espiritos.pdf` (338 p., tradução clássica de Guillon Ribeiro, FEB; não versionado no git).
  - 1.018 itens numerados (999 questões + 19 exposições; a nº 1011 não existe no original) + Introdução, Prolegômenos, notas introdutórias, Conclusão, notas da editora e 8 rodapés (**1.058 unidades**, **3.172 blocos**).
  - *Decisão conservadora:* `fontes/LE/` (338 p.) foi preservado intacto nesta expansão para não quebrar a correspondência literal das proposições e dos casos `V01–V20` já auditados; uma eventual migração para a edição FEB 2026 (528 p.) será feita em etapa própria com diff controlado.
- **`fontes/LM/` — *O Livro dos Médiuns*** (`python3 ferramentas/extrair_pentateuco.py`):
  - PDF oficial FEB: `LM_O_Livro_dos_Mediuns.pdf` (Guillon Ribeiro, 81ª ed. – 14ª impr., 4/2026).
  - 2 partes, 36 capítulos, 350 unidades contínuas (`LM-i0001`–`LM-i0350`), 6 textos auxiliares e 42 rodapés (**398 unidades**, **2.865 blocos**).
- **`fontes/ESE/` — *O Evangelho segundo o Espiritismo*** (`python3 ferramentas/extrair_pentateuco.py`):
  - PDF oficial FEB: `ESE_O_Evangelho_Segundo_o_Espiritismo.pdf` (Guillon Ribeiro, 131ª ed. – 19ª impr., 4/2026).
  - 28 capítulos, 478 unidades (`ESE-c01-i0001`–`ESE-c28-i0084`), 4 textos auxiliares e 50 rodapés (**532 unidades**, **1.417 blocos**).
- **`fontes/CI/` — *O Céu e o Inferno*** (`python3 ferramentas/extrair_pentateuco.py`):
  - PDF oficial FEB: `CI_O_Ceu_e_o_Inferno.pdf` (Manuel Justiniano Quintão, 61ª ed. – 15ª impr., 4/2026).
  - 2 partes, 19 capítulos, 249 unidades (`CI-p1cXX-iNNNN` e exemplos `CI-p2cXX-eNN`), 2 textos auxiliares e 101 rodapés (**352 unidades**, **2.542 blocos**).
- **`fontes/AG/` — *A Gênese*** (`python3 ferramentas/extrair_pentateuco.py`):
  - PDF oficial FEB: `AG_A_Genese.pdf` (Guillon Ribeiro, 53ª ed. – 15ª impr., 4/2026).
  - 3 partes, 18 capítulos, 516 unidades (`AG-c01-i0001`–`AG-c18-i0035`), 3 textos auxiliares e 308 rodapés (**827 unidades**, **1.679 blocos**).

### Apoio histórico do Codificador (`33.850 blocos`)

- **`fontes/OP/` — *Obras Póstumas*** (`python3 ferramentas/extrair_apoio.py`):
  - PDF oficial FEB: `OP_Obras_Postumas.pdf` (Guillon Ribeiro, 41ª ed. – 1ª impr., 7/2019).
  - 2 partes, 28 capítulos, 189 unidades principais, 6 textos auxiliares e 28 rodapés (**223 unidades**, **1.660 blocos**, **0 anomalias**).
- **`fontes/QEE/` — *O que é o Espiritismo*** (`python3 ferramentas/extrair_apoio.py`):
  - PDF oficial FEB: `QEE_O_que_e_o_Espiritismo.pdf` (Redação de *Reformador* 1884, 56ª ed. – 7ª impr., 11/2019).
  - 1 parte, 3 capítulos, 234 unidades principais, 4 textos auxiliares e 27 rodapés (**265 unidades**, **1.371 blocos**, **0 anomalias**).
- **`fontes/RE-1858/` … `fontes/RE-1869/` — *Revista Espírita*** (12 volumes anuais, `python3 ferramentas/extrair_re.py`):
  - PDFs oficiais FEB (`RE_1858.pdf` a `RE_1869.pdf`, tradução de Evandro Noleto Bezerra).
  - Extraída em granularidade enxuta por artigo/fascículo: **1.060 artigos/unidades principais** e 1.567 textos auxiliares/rodapés (**2.627 unidades**, **30.819 blocos**, **0 anomalias** nos 12 volumes).

- **Atenção:** páginas citadas são do PDF, não do livro impresso. Prefira sempre o ID canônico (`LE-q0004-2`, `LM-i0305-1`, `ESE-c26-i0007-1`, `CI-p1c11-i0004-1`, `AG-c01-i0055-1`, `OP-p1c01-i0001-1`, `QEE-c01-i0001-1`, `RE1858-m01-002-1`).

---

## 3. Estrutura do repositório

```
README.md                     # este arquivo
docs/decisoes.md              # decisões de cânone, traduções, camadas e direção do app web/mobile
design/stitch/                # Design System e protótipos (4 telas Web + Mobile) gerados no Google Stitch
fontes/
  pdf/                        # PDFs originais (ignorados pelo git)
  catalogo.json               # manifesto SHA-256 dos 20 PDFs oficiais FEB baixados
  LE/                         # Camada 0: O Livro dos Espíritos (3.172 blocos)
  LM/                         # Camada 0: O Livro dos Médiuns (2.865 blocos)
  ESE/                        # Camada 0: O Evangelho segundo o Espiritismo (1.417 blocos)
  CI/                         # Camada 0: O Céu e o Inferno (2.542 blocos)
  AG/                         # Camada 0: A Gênese (1.679 blocos)
  OP/                         # Camada 0 (apoio): Obras Póstumas (1.660 blocos)
  QEE/                        # Camada 0 (apoio): O que é o Espiritismo (1.371 blocos)
  RE-1858/ … RE-1869/         # Camada 0 (apoio): Revista Espírita 1858–1869 (30.819 blocos)
ferramentas/
  baixar_fontes.py            # baixa os 20 PDFs oficiais da FEB (febnet.org.br)
  extrair_le.py               # extrator determinístico do PDF de O Livro dos Espíritos
  extrair_pentateuco.py       # extrator determinístico baseado em bbox para LM, ESE, CI e AG
  extrair_apoio.py            # extrator determinístico para OP e QEE
  extrair_re.py               # extrator determinístico para Revista Espírita (RE-1858–RE-1869)
  verificar.py                # verificador completo (Camadas 0 a 5, fidelidade literal)
  compilar.py                 # compila o git em build/espiritai.db (SQLite FTS5) + build/grafo.json
  buscar.py                   # CLI de busca FTS5 + expansão por conceitos + impacto (CTE recursiva)
  test_verificar.py           # testes unitários do verificador
  test_compilar.py            # testes unitários do compilador e buscador
build/                        # artefatos compilados (ignorados pelo git)
web/
  servidor.py                   # servidor HTTP + API REST local (zero dependências externas)
  crivo.py                      # motor de triagem multi-obra, consultas enriquecidas e subgrafo focado
  llm.py                        # integração LLM BYOK/.env (Gemini/OpenAI/Anthropic/OpenRouter/Groq/DeepSeek/Ollama) + anti-SSRF + M-ANTI-ALUCINACAO
  test_api.py                   # testes de integração da API REST, BYOK e estáticos
  test_llm.py                   # testes do motor LLM, precedência, anti-SSRF e trava M-ANTI-ALUCINACAO
  static/                       # interface editorial PWA com tema claro/escuro e Configurações BYOK (index.html, styles.css, app.js, manifest.json)
espiritai.sh                    # lançador em 1 comando (compila se faltar e abre o navegador)
.env.example                    # modelo opcional para LLM de servidor e flag ESPIRITAI_ALLOW_LOCAL_LLM_URL
version.txt                     # versão atual do aplicativo (fonte única lida pelo backend)
CHANGELOG.md                    # histórico de releases gerado pelo Release Please
release-please-config.json      # configuração do Release Please (release-type: simple)
.release-please-manifest.json   # manifesto da versão atual para o Release Please
.github/workflows/release-please.yml # automação de PRs e tags de release na branch main
conhecimento/
  index.md                    # gerado: python3 ferramentas/verificar.py --estrito --index
  log.md                      # histórico cronológico das revisões
  regras.md                   # convenções detalhadas do formato
  conceitos/                  # C-* (56 conceitos controlados com termos_populares)
  proposicoes/                # P-* (266 proposições literais ancoradas na Camada 0)
  principios/                 # PR-* (45 princípios consolidados com incompativel_com)
  axiomas/                    # E* (estruturais), R* (revelação legados revogados)
  premissas/                  # O* (ponte empírica)
  definicoes/                 # D*
  teoremas/                   # T*
  meta/                       # M*, T5
verificacoes/
  piloto/                     # Camada 5: 20 casos auditados (V01–V20)
```

O formato é inspirado no **Open Knowledge Format (OKF)**: markdown com YAML
frontmatter, um conceito por arquivo, links formando um grafo, versionável em git.
O OKF organiza o conhecimento; o `verificar.py` é o que confere a consistência.

---

## 4. Formato de um nó

```yaml
---
type: Teorema            # Axioma | Premissa | Definicao | Teorema | Meta
id: T1                   # ^[A-Z][A-Z0-9_-]*$
title: "Independência do Universo"
enunciado: "O Universo não é Deus"   # obrigatório em Teorema
status: provado          # ver tabela em conhecimento/regras.md
scope: metafisica
source: "LE, P1, C1, q14-16"
depends_on: [O1, R2, E2]
proof:
  - afirma: "O Universo é efeito"
    regra: premissa
    de: [O1]
  - afirma: "O Universo não é Deus"
    regra: aplicacao_esquema
    de: [1, 2, 3]
---
```

O corpo do arquivo traz a explicação em prosa. A prova legível por máquina fica no
frontmatter.

Regras de inferência aceitas e invariantes completos: `conhecimento/regras.md`.

---

## 5. Regras de ouro (não violar)

1. **Minimalidade axiomática:** se algo pode ser derivado, não deve ser axioma.
2. **Nunca "consertar" um teorema que falhou adicionando a conclusão como axioma.**
   Registre a lacuna como conjectura ou hipótese auxiliar explícita.
3. **Revogar, não apagar:** um axioma substituído fica `status: revogado`, com o registro do que o substituiu.
4. **Propagação:** se um axioma muda, os descendentes não podem continuar `provado`.
5. **`depends_on` é exatamente o conjunto de IDs globais citados na prova.**
6. **A conclusão (último passo) deve ser idêntica ao `enunciado`.**
7. **Separe `status` lógico de confiança editorial.**
8. **Não misture níveis:** observação empírica é `Premissa`, não `Teorema`.
9. **IDs em maiúsculas** (`T4B`, não `T4b`).
10. Depois de qualquer alteração: rodar o verificador e atualizar `log.md`.

---

## 6. Estado atual (2026-12-23 · v0.1.0)

Saída do verificador estrito (`python3 ferramentas/verificar.py --estrito --index`):

```
EspiritAI — Relatório de verificação
Camada 0 (fontes): obras=['AG', 'CI', 'ESE', 'LE', 'LM', 'OP', 'QEE', 'RE-1858', 'RE-1859', 'RE-1860', 'RE-1861', 'RE-1862', 'RE-1863', 'RE-1864', 'RE-1865', 'RE-1866', 'RE-1867', 'RE-1868', 'RE-1869'] | blocos=45525
Camadas 1–4 (conhecimento): 418 nós | arestas: 421 (depends_on=23, suporte=264, relacoes=134)
  Por tipo: {'Axioma': 29, 'Conceito': 56, 'Definicao': 4, 'Meta': 7, 'Premissa': 3, 'Principio': 45, 'Proposicao': 266, 'Teorema': 8}
  Por status: {'aceito': 387, 'conjectura': 1, 'provado': 7, 'revogado': 23}
Camada 5 (verificacoes): 20 caso(s)
OK
```

Artefatos compilados (`python3 ferramentas/compilar.py`):

- `build/espiritai.db`: `68.044,0 KB` (SQLite FTS5 + grafo, `PRAGMA integrity_check = ok`, `PRAGMA foreign_key_check = []`)
- `build/grafo.json`: `311,7 KB` (`19` obras, `6.282` unidades, `45.525` blocos | `418` nós, `1.657` arestas | `20` verificações)
- Suíte automatizada: **40/40 testes passando** (`21/21` em `ferramentas/`, `19/19` em `web/test_api.py` + `web/test_llm.py`) e `node --check web/static/app.js` **OK**.

Famílias de nós e destaques da expansão:

- `M-*`, `T5`, `M2`: 7 meta-princípios e notas de limite (incluindo `M-HIERARQUIA`, `M-CUEE`, `M-FE-RACIOCINADA`, `M-CIENCIA` e `M-ANTI-ALUCINACAO`).
- `C-*`: 56 conceitos controlados com `termos_populares` (Onda 4 adicionou 8 conceitos: perdão/reconciliação, indulgência, amor aos inimigos, orgulho/humildade, egoísmo, caridade moral e animais/princípio inteligente).
- `P-*`: 266 proposições literais cobrindo as 5 obras do Pentateuco (`LE` P1–P4, `LM`, `ESE`, `CI` e `AG`; Onda 4 acrescentou 58 proposições, incluindo pluralidade dos mundos habitados em `ESE`/`AG`).
- `PR-*`: 45 princípios consolidados com `incompativel_com` (Onda 4 adicionou 7 princípios e ampliou `PR-PLURALIDADE-MUNDOS`).
- `E1–E6`: axiomas estruturais; `O1–O3`: premissas de ponte; `D1–D4`: definições.
- `R*`: 23 axiomas de revelação legados (**revogados** com `substituido_por`).
- `T1, T2, T3, T4, T6, T7, T8`: teoremas provados; `T4B`: conjectura ("Deus não tem fim").
- `V01–V20`: 20 casos de verificação em `verificacoes/piloto/` (`V01–V08` revisados com cruzamento multi-obra; `V09–V20` cobrindo obsessão/possessão, aborto, eutanásia, anjos/demônios, pena de morte, casamento/divórcio, fatalidade, superstições/talismãs, adivinhação/futuro, prece, passe/magnetismo e desigualdade social/propriedade).
- **Motor LLM (`web/llm.py`):** diagnóstico claro e sanitizado de erros HTTP 401/403/404/429 (sem expor chaves/tokens), envio de credencial Gemini via header `x-goog-api-key` com normalização de prefixos `google/` e `models/`, hierarquia explícita entre Pentateuco (primário) e obras de apoio (`OP`, `QEE`, `RE-*`) no prompt, trava contextual `LE`/`QEE`/`OP` e bateria de testes offline + **validação live Gemini em `2026-12-22`**: chave `AQ.` vinculada a conta de serviço (novo padrão obrigatório do Google Cloud/AI Studio) autenticou com `HTTP 200` em `generativelanguage.googleapis.com` (`50` modelos disponíveis); `gemini-2.5-flash` retornou `HTTP 404` (*"no longer available to new users"*) recomendando **`gemini-3.5-flash-lite`**; bateria real em `passar_pelo_crivo(..., modo="llm")` contra `build/espiritai.db` validou 3 afirmações inéditas (perdão/vingança → `INCOMPATIVEL_DIRETO` `1,76s`, animais → `INCOMPATIVEL_DIRETO` `1,74s`, previsão de IA 2030 → `NAO_ABORDADO` `1,44s` sem alucinação) e `gemini-4-hydrogen` também validado em `8,01s`. *(Nota: nunca exponha ou versione `.env` ou `Dados.txt`.)*
- **Configuração de LLM por usuário (BYOK no `localStorage`):** página de **Configurações** (`#config`) permitindo que cada visitante informe seu próprio provedor, API Key e modelo — persistidos apenas no navegador (`espiritai_llm_config`), com precedência estrita **`localStorage` > `.env` > modo local** (sem fallback silencioso para `.env` em caso de erro). Inclui catálogo com 7 opções (`Gemini`, `OpenAI`, `Anthropic`, `OpenRouter`, `Groq`, `DeepSeek` e `Personalizado / Ollama`), instruções por provedor, listagem dinâmica de modelos e teste de conexão usando exclusivamente a chave do usuário, além de alerta inicial dispensável (`espiritai_llm_banner_dismissed`, suprimido se `.env` estiver ativo) e proteção **anti-SSRF** (endpoints locais `localhost`/IPs privados bloqueados em servidores públicos).
- **Tema claro/escuro e UX:** toggle de tema na toolbar com persistência em `localStorage` (`espiritai_theme`), aplicação antes da primeira pintura (anti-FOUC) e paleta adaptada para o grafo SVG; popover **“Sobre o EspiritAI”** exibindo a versão do app (`version.txt`) e link para as notas da release.
- **Versionamento automatizado:** **Release Please** configurado em `release-please-config.json`, `.release-please-manifest.json`, `version.txt`, `CHANGELOG.md` e `.github/workflows/release-please.yml` (branch `main`).

Teoremas provados, em resumo:

| ID | Enunciado |
|----|-----------|
| T1 | O Universo não é Deus |
| T2 | Não há muitos deuses |
| T3 | O acaso não é causa primária |
| T4 | Deus não tem começo |
| T6 | O Universo não é composto apenas de matéria |
| T7 | O homem não provém de um único casal |
| T8 | A inteligência não é atributo do princípio vital |

---

## 7. Como continuar

```bash
cd <raiz do projeto>
python3 ferramentas/verificar.py --estrito --index # valida todas as camadas (0 erros, 0 avisos) e atualiza index.md
python3 ferramentas/compilar.py                     # gera build/espiritai.db (SQLite FTS5) + build/grafo.json
python3 ferramentas/buscar.py "alienígena"          # busca com expansão pelo grafo de conceitos
python3 ferramentas/buscar.py --impacto P-LE-0001-B # análise de impacto via CTE recursiva SQL
./espiritai.sh                                      # inicia o app web (compila se faltar e abre http://127.0.0.1:8080)
python3 web/servidor.py --port 8080                 # alternativa direta (sem abrir navegador)
python3 -m unittest discover ferramentas -v         # executa a suíte do verificador, compilador e buscador (21 testes)
python3 -m unittest web/test_api.py web/test_llm.py -v # executa testes de API, LLM, BYOK e trava anti-alucinação (19 testes)
node --check web/static/app.js                      # valida sintaxe do frontend
```

Fluxo para adicionar conhecimento:

1. Ler o trecho da fonte (PDF em blocos pequenos).
2. Decidir o que é axioma, premissa de ponte, definição, teorema ou meta.
3. Criar o arquivo em `conhecimento/<pasta>/<ID>.md` com o frontmatter completo.
4. Se for teorema, escrever o livro de prova com regras conhecidas.
5. Rodar o verificador; corrigir erros.
6. Atualizar `conhecimento/log.md` com a data e o que entrou/mudou/foi invalidado.
7. Regenerar `index.md`.

### Deploy público (VPS / `espiritai.com.br`)

- **Não defina chaves de API no `.env` da VPS:** sem chaves no servidor, visitantes sem chave própria usam apenas o modo local (`V01–V20` + FTS5/grafo), evitando consumo dos créditos do proprietário.
- **HTTPS obrigatório e sem log de body:** configure o proxy reverso (Nginx/Caddy) com TLS e desabilite o logging de corpo (`request body`) das requisições, pois `llm_config` trafega apenas em memória por requisição.
- **Proteção anti-SSRF:** em bind público (`--host 0.0.0.0`) ou com `ESPIRITAI_ALLOW_LOCAL_LLM_URL=0`, URLs locais (`localhost`, `127.0.0.1`) e IPs privados/link-local são bloqueados automaticamente em endpoints personalizados.

### Releases e versionamento

- Use **Conventional Commits** na branch `main` (ex.: `feat: ...`, `fix: ...`, `perf: ...`).
- O workflow `.github/workflows/release-please.yml` abre automaticamente um PR de release atualizando `version.txt`, `.release-please-manifest.json` e `CHANGELOG.md`, e cria a tag/release no GitHub ao fazer merge.

Próximos passos sugeridos:

- Publicar e configurar HTTPS/reverse proxy para `espiritai.com.br` sem chaves de IA no `.env` do servidor.
- Planejar migração controlada de `fontes/LE/` (Guillon Ribeiro, 338 p.) para a edição FEB 2026 (528 p.) validando todas as citações existentes.
- Fase 5c: evoluir índice para PostgreSQL + `JSONB` + `pgvector` (busca semântica) e empacotar o app mobile offline.

---

## 8. Limitações conhecidas

- O verificador confere a **estrutura** das provas (referências, fechamento,
  ciclos, aridade das regras), não a validade semântica de cada inferência.
- Alguns axiomas de ponte (`E5`, `E6`, `O*`) são assumidos e podem ser contestados
  independentemente da doutrina.
- O repositório é versionado em git (`log.md` registra o histórico semântico das revisões do bundle).
- A tradução do PDF pode conter erros de transcrição; o extrator `ferramentas/extrair_le.py` preserva o texto literal e registra qualquer correção de artefato de PDF em `fontes/LE/relatorio.txt`.
- A Camada 0 cobre as 5 obras do Pentateuco (`11.675` blocos; `fontes/LE/` preservado intencionalmente na edição Guillon Ribeiro de 338 p. para manter integridade das referências auditadas; `LM`, `ESE`, `CI` e `AG` provêm das edições FEB de 4/2026) e as 14 obras de apoio histórico de Allan Kardec (`OP`, `QEE` e `RE-1858`–`RE-1869`: `33.850` blocos), totalizando `45.525` blocos em `19` obras. As Camadas 1–3 trazem Ondas 1–4 (`56` conceitos, `266` proposições, `45` princípios) e a Camada 5 traz `20` casos auditados (`V01–V20`). O detalhamento fino por capítulo e a eventual reextração controlada do `LE` FEB 2026 (528 p.) ficam para etapas futuras (ver `docs/decisoes.md`).
- A bateria de LLM (`web/test_llm.py`) valida offline o comportamento de prompt multi-obra, header `x-goog-api-key`, diagnósticos HTTP e trava `M-ANTI-ALUCINACAO`; a integração live contra `generativelanguage.googleapis.com` foi validada em `2026-12-22` com `gemini-3.5-flash-lite` e `gemini-4-hydrogen` usando chave `AQ.` vinculada a conta de serviço (`gemini-2.5-flash` deixou de estar disponível para novos usuários).
