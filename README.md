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

## 2. Fonte

- PDF de origem: `fontes/pdf/O Livro dos Espiritos.pdf` (não versionado no git; 338 páginas, tradução clássica de Guillon Ribeiro, FEB).
- Texto literal extraído (Camada 0): `fontes/LE/` — gerado deterministicamente por `python3 ferramentas/extrair_le.py`:
  - `fontes/LE/questoes/q0001.md` … `q1019.md`: 1.018 itens numerados (999 questões + 19 exposições de Kardec; a nº 1011 não existe no original).
  - `fontes/LE/textos/`: Introdução, Prolegômenos, notas introdutórias de capítulos, Conclusão, notas da editora e rodapés.
  - `fontes/LE/le.jsonl`, `textos.jsonl`, `estrutura.json`, `fonte.json` e `relatorio.txt`.
- Primeira Parte, "Das causas primárias": páginas **41–61** do PDF.
  - Cap. I — De Deus: p. 41–44
  - Cap. II — Dos elementos gerais do Universo: p. 45–49
  - Cap. III — Da Criação: p. 50–56
  - Cap. IV — Do princípio vital: p. 57–60
  - p. 61: abertura da Parte Segunda
- As citações no bundle usam o formato `LE, P1, C1, q4` (ou ID estável `LE-q0004`).
- **As páginas citadas são do PDF, não do livro impresso.** Prefira sempre a numeração canônica da questão como referência estável.

---

## 3. Estrutura do repositório

```
README.md                     # este arquivo
docs/decisoes.md              # decisões de cânone, traduções, camadas e direção do app web/mobile
design/stitch/                # Design System e protótipos (4 telas Web + Mobile) gerados no Google Stitch
fontes/
  pdf/                        # PDFs originais (ignorados pelo git)
  LE/                         # Camada 0: texto literal extraído de O Livro dos Espíritos
ferramentas/
  baixar_fontes.py            # baixa os 20 PDFs oficiais da FEB (febnet.org.br)
  extrair_le.py               # extrator determinístico do PDF de O Livro dos Espíritos
  verificar.py                # verificador completo (Camadas 0 a 5, fidelidade literal)
  compilar.py                 # compila o git em build/crivarium.db (SQLite FTS5) + build/grafo.json
  buscar.py                   # CLI de busca FTS5 + expansão por conceitos + impacto (CTE recursiva)
  test_verificar.py           # testes unitários do verificador
  test_compilar.py            # testes unitários do compilador e buscador
build/                        # artefatos compilados (ignorados pelo git)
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

## 6. Estado atual (2026-12-21)

Saída do verificador:

```
Conceitos: 46 | Arestas: 22
Por tipo: {'Axioma': 29, 'Definicao': 4, 'Meta': 2, 'Premissa': 3, 'Teorema': 8}
Por status: {'aceito': 35, 'conjectura': 1, 'provado': 7, 'revogado': 3}
OK
```

Famílias de nós:

- `E1–E6`: axiomas estruturais (causalidade, distinção causa/efeito, matéria,
  não-contradição, casal único, atributo de agente).
- `O1–O3`: premissas de ponte empíricas.
- `R1, R2, R8–R18`, `R3A–R3E`, `R11A–R11B`, `R17A–R17B`: axiomas de revelação.
- `R3`, `R11`, `R17`: **revogados** e desdobrados em sub-axiomas.
- `D1–D4`: definições.
- `T1, T2, T3, T4, T6, T7, T8`: teoremas provados.
- `T4B`: conjectura ("Deus não tem fim") — falta a ponte entre imutabilidade e não-cessação.
- `T5, M2`: meta (limite de compreensão; questões em aberto).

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
python3 -m unittest discover ferramentas            # executa toda a suíte de testes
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
- O bundle em `conhecimento/` já usa o esquema v2 para toda a Parte 1 do LE (`python3 ferramentas/verificar.py --estrito` passa com 0 erros e 0 avisos); as Partes 2–4 do LE e as demais obras do Pentateuco entram na Fase 4 (ver `docs/decisoes.md`).
