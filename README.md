# Crivarium — Base estruturada e crivo racional da Doutrina Espírita

**Crivarium** é uma base de conhecimento auditável e legível por humanos e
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

## 2. Fontes (Camada 0 — Pentateuco completo)

As cinco obras básicas de Allan Kardec já estão extraídas deterministicamente em
`fontes/<OBRA>/` (**11.675 blocos literais**), com IDs canônicos estáveis,
JSONL, Markdown e relatórios de auditoria (**0 anomalias**):

- **`fontes/LE/` — *O Livro dos Espíritos*** (`python3 ferramentas/extrair_le.py`):
  - PDF de origem: `fontes/pdf/O Livro dos Espiritos.pdf` (338 p., tradução clássica de Guillon Ribeiro, FEB; não versionado no git).
  - 1.018 itens numerados (999 questões + 19 exposições; a nº 1011 não existe no original) + Introdução, Prolegômenos, notas introdutórias, Conclusão, notas da editora e 8 rodapés (**3.172 blocos**).
- **`fontes/LM/` — *O Livro dos Médiuns*** (`python3 ferramentas/extrair_pentateuco.py`):
  - PDF oficial FEB: `LM_O_Livro_dos_Mediuns.pdf` (Guillon Ribeiro, 81ª ed. – 14ª impr., 4/2026).
  - 2 partes, 36 capítulos, 350 unidades contínuas (`LM-i0001`–`LM-i0350`), 6 textos auxiliares e 42 rodapés (**2.865 blocos**).
- **`fontes/ESE/` — *O Evangelho segundo o Espiritismo*** (`python3 ferramentas/extrair_pentateuco.py`):
  - PDF oficial FEB: `ESE_O_Evangelho_Segundo_o_Espiritismo.pdf` (Guillon Ribeiro, 131ª ed. – 19ª impr., 4/2026).
  - 28 capítulos, 478 unidades (`ESE-c01-i0001`–`ESE-c28-i0084`), 4 textos auxiliares e 50 rodapés (**1.417 blocos**).
- **`fontes/CI/` — *O Céu e o Inferno*** (`python3 ferramentas/extrair_pentateuco.py`):
  - PDF oficial FEB: `CI_O_Ceu_e_o_Inferno.pdf` (Manuel Justiniano Quintão, 61ª ed. – 15ª impr., 4/2026).
  - 2 partes, 19 capítulos, 249 unidades (`CI-p1cXX-iNNNN` e exemplos `CI-p2cXX-eNN`), 2 textos auxiliares e 101 rodapés (**2.542 blocos**).
- **`fontes/AG/` — *A Gênese*** (`python3 ferramentas/extrair_pentateuco.py`):
  - PDF oficial FEB: `AG_A_Genese.pdf` (Guillon Ribeiro, 53ª ed. – 15ª impr., 4/2026).
  - 3 partes, 18 capítulos, 516 unidades (`AG-c01-i0001`–`AG-c18-i0035`), 3 textos auxiliares e 308 rodapés (**1.679 blocos**).

- **Atenção:** páginas citadas são do PDF, não do livro impresso. Prefira sempre o ID canônico (`LE-q0004-2`, `LM-i0305-1`, `ESE-c26-i0007-1`, `CI-p1c11-i0004-1`, `AG-c01-i0055-1`).
- *(Apoio histórico já baixado em `fontes/pdf/`, ainda não extraído: *Obras Póstumas*, *O que é o Espiritismo* e *Revista Espírita* 1858–1869.)*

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
ferramentas/
  baixar_fontes.py            # baixa os 20 PDFs oficiais da FEB (febnet.org.br)
  extrair_le.py               # extrator determinístico do PDF de O Livro dos Espíritos
  extrair_pentateuco.py       # extrator determinístico baseado em bbox para LM, ESE, CI e AG
  verificar.py                # verificador completo (Camadas 0 a 5, fidelidade literal)
  compilar.py                 # compila o git em build/crivarium.db (SQLite FTS5) + build/grafo.json
  buscar.py                   # CLI de busca FTS5 + expansão por conceitos + impacto (CTE recursiva)
  test_verificar.py           # testes unitários do verificador
  test_compilar.py            # testes unitários do compilador e buscador
build/                        # artefatos compilados (ignorados pelo git)
web/
  servidor.py                   # servidor HTTP + API REST local (zero dependências externas)
  crivo.py                      # motor de triagem, consultas enriquecidas e subgrafo focado
  llm.py                        # integração LLM opcional (OpenAI/Ollama/Anthropic/Gemini) + trava anti-alucinação
  test_api.py                   # testes de integração da API REST e estáticos
  test_llm.py                   # testes do motor LLM e da trava M-ANTI-ALUCINACAO
  static/                       # interface editorial PWA (index.html, styles.css, app.js, manifest.json)
crivarium.sh                    # lançador em 1 comando (compila se faltar e abre o navegador)
.env.example                    # modelo opcional para habilitar LLM aterrado em .env
conhecimento/
  index.md                    # gerado: python3 ferramentas/verificar.py --index
  log.md                      # histórico cronológico das revisões
  regras.md                   # convenções detalhadas do formato
  axiomas/                    # E* (estruturais), R* (revelação)
  premissas/                  # O* (ponte empírica)
  definicoes/                 # D*
  teoremas/                   # T*
  meta/                       # M*, T5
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

## 6. Estado atual (2026-12-22)

Saída do verificador estrito:

```
Crivarium — Relatório de verificação
Camada 0 (fontes): obras=['AG', 'CI', 'ESE', 'LE', 'LM'] | blocos=11675
Camadas 1–4 (conhecimento): 345 nós | arestas: 335 (depends_on=23, suporte=205, relacoes=107)
  Por tipo: {'Axioma': 29, 'Conceito': 48, 'Definicao': 4, 'Meta': 7, 'Premissa': 3, 'Principio': 38, 'Proposicao': 208, 'Teorema': 8}
  Por status: {'aceito': 314, 'conjectura': 1, 'provado': 7, 'revogado': 23}
Camada 5 (verificacoes): 8 caso(s)
OK
```

Famílias de nós:

- `M-*`, `T5`, `M2`: 7 meta-princípios e notas de limite (incluindo `M-CUEE`, `M-FE-RACIOCINADA` e `M-CIENCIA`, ancorados em `LE`, `ESE` e `AG`).
- `C-*`: 48 conceitos controlados com `termos_populares`.
- `P-*`: 208 proposições literais cobrindo as 5 obras do Pentateuco (`LE` P1–P4, `LM`, `ESE`, `CI` e `AG`).
- `PR-*`: 38 princípios consolidados com `incompativel_com`.
- `E1–E6`: axiomas estruturais; `O1–O3`: premissas de ponte; `D1–D4`: definições.
- `R*`: 23 axiomas de revelação legados (**revogados** com `substituido_por`).
- `T1, T2, T3, T4, T6, T7, T8`: teoremas provados; `T4B`: conjectura ("Deus não tem fim").
- `V01–V08`: 8 casos de verificação (`V06` promovido a `INCOMPATIVEL_DIRETO` com cobertura completa).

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
python3 ferramentas/verificar.py --estrito          # valida todas as camadas (0 erros, 0 avisos)
python3 ferramentas/verificar.py --index            # regenera conhecimento/index.md
python3 ferramentas/compilar.py                     # gera build/crivarium.db (SQLite FTS5) + build/grafo.json
python3 ferramentas/buscar.py "alienígena"          # busca com expansão pelo grafo de conceitos
python3 ferramentas/buscar.py --impacto P-LE-0001-B # análise de impacto via CTE recursiva SQL
./crivarium.sh                                      # inicia o app web (compila se faltar e abre http://127.0.0.1:8080)
python3 web/servidor.py --port 8080                 # alternativa direta (sem abrir navegador)
python3 -m unittest discover ferramentas            # executa a suíte do verificador, compilador e buscador
python3 -m unittest web/test_api.py web/test_llm.py # executa testes de API, LLM e trava anti-alucinação
```

Fluxo para adicionar conhecimento:

1. Ler o trecho da fonte (PDF em blocos pequenos).
2. Decidir o que é axioma, premissa de ponte, definição, teorema ou meta.
3. Criar o arquivo em `conhecimento/<pasta>/<ID>.md` com o frontmatter completo.
4. Se for teorema, escrever o livro de prova com regras conhecidas.
5. Rodar o verificador; corrigir erros.
6. Atualizar `conhecimento/log.md` com a data e o que entrou/mudou/foi invalidado.
7. Regenerar `index.md`.

Próximos passos sugeridos:

- Refinar `M2` (limite do conhecimento / origem de espírito e matéria / eternidade da matéria).
- Prosseguir para a Parte Segunda ("Do mundo espírita") no mesmo esquema.
- Opcional: dar semântica real a um subconjunto em Lean/Coq, mantendo o OKF como
  camada legível.

---

## 8. Prompt de retomada (para outro modelo)

> Você está retomando o projeto de análise axiomática de *O Livro dos Espíritos*
> (Primeira Parte) em `<raiz do projeto>`. Leia `README.md`, `conhecimento/regras.md`,
> `conhecimento/index.md` e `conhecimento/log.md`. O bundle OKF em `conhecimento/`
> é validado por `python3 ferramentas/verificar.py` (deve imprimir `OK`). Cada nó é
> um markdown com frontmatter YAML; teoremas provados têm `depends_on` e um
> `proof` com passos `afirma`/`regra`/`de`.
>
> Regras: trate as afirmações de Kardec como axiomas de revelação (`R*`), separe
> premissas empíricas (`O*`), derive teoremas (`T*`) e nunca adicione uma conclusão
> como axioma para "consertar" uma prova. Revogue axiomas em vez de apagá-los. IDs
> em maiúsculas. Após cada mudança, rode o verificador, atualize `log.md` e regenere
> `index.md`.
>
> Tarefa: refinar o nó `M2` em sub-nós (limite do conhecimento; origem de
> espírito e matéria; eternidade da matéria) e depois prosseguir com a Parte
> Segunda do livro, mantendo o mesmo padrão de granularidade e os invariantes acima.

---

## 9. Limitações conhecidas

- O verificador confere a **estrutura** das provas (referências, fechamento,
  ciclos, aridade das regras), não a validade semântica de cada inferência.
- Alguns axiomas de ponte (`E5`, `E6`, `O*`) são assumidos e podem ser contestados
  independentemente da doutrina.
- O repositório é versionado em git (`log.md` registra o histórico semântico das revisões do bundle).
- A tradução do PDF pode conter erros de transcrição; o extrator `ferramentas/extrair_le.py` preserva o texto literal e registra qualquer correção de artefato de PDF em `fontes/LE/relatorio.txt`.
- A Camada 0 cobre as 5 obras do Pentateuco (`fontes/LE/` ainda provém do PDF Guillon Ribeiro de 338 p.; `LM`, `ESE`, `CI` e `AG` provêm das edições FEB de 4/2026). As Camadas 1–3 já trazem o núcleo estruturante e temático das 5 obras (**Ondas 1–3**: 48 conceitos, 208 proposições, 38 princípios); o detalhamento fino por capítulo de `LE` P2–P4, `LM`, `ESE`, `CI` e `AG` continua nas próximas ondas da Fase 4b (ver `docs/decisoes.md`).
