# Regras do EspiritAI (Esquema v2)

Convenções, tipos de nós, arestas, regras de inferência e invariantes validados
por `python3 ferramentas/verificar.py`.

---

## 1. Arquitetura em camadas e diretórios

```
fontes/<OBRA>/                 # Camada 0 — texto literal extraído (imutável, JSONL + MD)
conhecimento/
  index.md                     # gerado por: python3 ferramentas/verificar.py --index
  log.md                       # histórico cronológico das revisões
  regras.md                    # este documento
  proposicoes/                 # Camada 1 — P-* (afirmações atômicas com citação literal)
  conceitos/                   # Camada 2 — C-* (glossário, sinônimos, sentido doutrinário)
  principios/                  # Camada 3 — PR-* (síntese consolidada + teses incompatíveis)
  meta/                        # Meta-princípios — M-* (autoridade, CUEE, Ciência, limites)
  teoremas/                    # Camada 4 — T-* (derivações formais complementares)
  axiomas/                     # Camada 4 — E* (estruturais lógicos) e R* (legado Fase 0)
  premissas/                   # Camada 4 — O* (premissas empíricas genuínas)
  definicoes/                  # Camada 4 — D* (definições operacionais de prova)
verificacoes/                  # Camada 5 — V* (casos de verificação e testes de regressão)
```

---

## 2. Convenção de IDs

Todos os IDs globais seguem `^[A-Z][A-Z0-9_-]*$` (sempre em maiúsculas, únicos no repositório):

| Tipo | Prefixo padrão | Exemplo |
|---|---|---|
| `Proposicao` | `P-<OBRA>-<ITEM>-<LETRA>` | `P-LE-0013-A`, `P-LE-P1C04-A` |
| `Conceito` | `C-<SLUG>` | `C-DEUS`, `C-METEMPSICOSE`, `C-CASTIGO` |
| `Principio` | `PR-<SLUG>` | `PR-ESPIRITO-NAO-RETROGRADA` |
| `Meta` | `M-<SLUG>` (ou legado `M2`, `T5`) | `M-HIERARQUIA`, `M-CIENCIA`, `M-CUEE` |
| `Teorema` | `T<N>` ou `T-<SLUG>` | `T1`, `T8` |
| `Axioma` | `E<N>` (lógico) / `R<N>` (legado) | `E1`, `E2` |
| `Premissa` | `O<N>` (empírica genuína) | `O1`, `O3` |
| `Definicao` | `D<N>` | `D1`, `D4` |
| `Verificacao` | `V<NN>` ou `V-<SLUG>` | `V01`, `V03` |

---

## 3. Esquema por tipo de nó

### 3.1 `Proposicao` (Camada 1 — `conhecimento/proposicoes/`)

Registra fielmente o que a fonte afirma, **mesmo quando também puder ser derivado**
por um teorema. A minimalidade axiomática **não** se aplica à Camada 1.

```yaml
---
type: Proposicao
id: P-LE-0013-A
title: "Eternidade de Deus"
enunciado: "Deus é eterno"
citacao: "Deus é eterno. Se tivesse tido princípio, teria saído do nada..."
fonte:
  obra: LE                    # código da obra em fontes/<OBRA>/
  nivel: 1                    # 1 = Codificação (Kardec) | 2 = Obras complementares
  bloco_id: LE-q0013-3        # ID exato em fontes/<OBRA>/*.jsonl (ou lista 'blocos')
  questao: 13                 # opcional (conforme a obra)
  pagina_pdf: 43              # opcional
voz: comentario_kardec        # espiritos | mensagem_mediunica | comentario_kardec | exposicao_kardec | introducao | prolegomenos | conclusao | nota_rodape | nota_editora
assinatura: "São Luís"        # opcional (quando há comunicação assinada)
modalidade: categorica        # categorica | provavel | condicional | incognoscivel | alegorica
polaridade: afirma            # afirma | nega | indeterminado
condicoes: []                 # opcional: atenuantes ou pré-condições explícitas
conceitos: [C-DEUS]           # IDs de Conceito (C-*)
derivavel_de: [T4, T4B]       # opcional: teoremas que derivam esta proposição
relacoes:                     # opcional: arestas tipadas
  - tipo: refina
    alvo: P-LE-0001-A
    nota: "Detalha os atributos da causa primária"
status: aceito                # aceito | revisar | revogado
scope: metafisica             # ver tabela de escopos na seção 4
---
```

- **Trava anti-alucinação:** `fonte.bloco_id` (e cada item de `fonte.blocos`) deve existir em `fontes/`. Além disso, `citacao` (dividida por `[...]`, se houver elipse) deve ocorrer literalmente no texto do(s) bloco(s) citado(s), ignorando apenas diferença de espaços e pontuação de borda.

### 3.2 `Conceito` (Camada 2 — `conhecimento/conceitos/`)

Glossário controlado que desambigua termos populares e termos redefinidos pela doutrina.

```yaml
---
type: Conceito
id: C-CASTIGO
title: "Castigo / Punição"
enunciado: "Consequência natural e educativa da infração das leis divinas, jamais vingança arbitrária"
termos_populares: ["castigo de Deus", "punição divina", "pecado", "vingança divina"]
sentido_vulgar: "Pena imposta arbitrariamente por uma divindade encolerizada"
sentido_doutrinario: "Efeito natural da violação da lei divina, voltado à reabilitação do Espírito"
alertas_de_uso:
  - "O termo 'castigo' aparece em Kardec, mas sempre em sentido educativo e não vingativo."
blocos_referencia: [LE-q0964-2, LE-q1009-11]
relacoes:
  - tipo: relacionado
    alvo: C-LEI-DIVINA
status: aceito                # aceito | revisar | obsoleto
scope: doutrina
---
```

### 3.3 `Principio` (Camada 3 — `conhecimento/principios/`)

Síntese consolidada entre questões e obras — **primeira camada consultada na checagem de coerência**.

```yaml
---
type: Principio
id: PR-ESPIRITO-NAO-RETROGRADA
title: "Não retrogradação do Espírito"
enunciado: "O Espírito pode estacionar, mas não retrograda; o Espírito humano não reencarna em corpo de animal"
nivel_autoridade: 1           # 1 = Codificação | 2 = Obras complementares
suporte: [P-LE-0118-A, P-LE-0612-A]   # obrigatório (não vazio quando status: aceito)
conceitos: [C-REENCARNACAO, C-METEMPSICOSE]
condicoes: []
ressalvas:
  - "O ponto inicial pré-humano do princípio inteligente permanece em aberto (LE-q0613-5)."
incompativel_com:
  - tese: "Um Espírito humano pode reencarnar em corpo de animal (metempsicose regressiva)"
    tipo: contradicao_direta  # contradicao_direta | contradicao_derivada | tensao
  - tese: "O Espírito pode perder definitivamente o progresso intelectual já conquistado"
    tipo: contradicao_direta
relacoes: []
status: aceito                # aceito | revisar | revogado
scope: doutrina
---
```

### 3.4 `Meta` (`conhecimento/meta/`)

Afirmações sobre o próprio sistema, limites epistemológicos e critérios de arbitragem entre fontes.

```yaml
---
type: Meta
id: M-CIENCIA
title: "Aliança e progressividade diante da Ciência"
enunciado: "A Doutrina Espírita não opõe interpretações literais ou alegóricas a fatos comprovados pela Ciência"
blocos_referencia: [LE-q0019-2, LE-q0059-4, LE-q0059-6, LE-q0059-9]
depends_on: []                # opcional
relacoes: []
status: aceito                # aceito | conjectura | a_reverificar | revogado
scope: epistemologia
---
```

### 3.5 `Teorema`, `Axioma`, `Premissa`, `Definicao` (Camada 4 — camada dedutiva complementar)

Mantidos para consequências **não declaradas explicitamente** no texto que decorrem da combinação de proposições/princípios.

```yaml
---
type: Teorema
id: T8
title: "A inteligência não é atributo do princípio vital"
enunciado: "A inteligência não é atributo do princípio vital"
status: provado               # provado | conjectura | refutado | a_reverificar | obsoleto
scope: metafisica
source: "LE, P1, C4, q71"
depends_on: [O3, P-LE-P1C04-A, P-LE-0062-A, E6]
proof:
  - afirma: "As plantas vivem e não pensam"
    regra: premissa
    de: [O3]
  - afirma: "..."
    regra: aplicacao_esquema
    esquema: "∀x (P(x) → Q(x)), P(a) ⊢ Q(a)"   # recomendado (sem 'esquema' gera aviso)
    de: [1, 2]
---
```

#### Critério explícito de classificação (`E*` vs `O*` vs `P*`/`R*`)

Para evitar ambiguidade entre camadas:
- **`E*` (Axioma estrutural):** apenas princípios formais/lógicos independentes de doutrina e de fatos empíricos (ex.: não-contradição, identidade, transitividade). Teses substantivas ou pontes metafísicas **não** devem usar `scope: logica`; se forem hipóteses auxiliares de uma prova, devem declarar explicitamente seu caráter de hipótese/ponte (`scope: metafisica` ou `operacional`).
- **`O*` (Premissa empírica):** apenas afirmações observacionais/científicas amplamente verificáveis (ex.: "as plantas vivem e não pensam"). Interpretações filosóficas sobre a ordem do Universo (como "unidade de vistas") são teses filosóficas/doutrinárias, não observações empíricas puras.
- **`P*` (Proposição):** substitui `R*` (legado da Fase 0) para toda afirmação extraída das obras.

### 3.6 `Verificacao` (Camada 5 — `verificacoes/`)

Relatório auditável de análise de uma afirmação ou texto externo; funciona também como teste de regressão da base.

```yaml
---
type: Verificacao
id: V03
titulo: "Eu posso ser um alienígena? (Espírito que evoluiu em outros mundos)"
data: "2026-12-22"
base_consultada: [LE]
cobertura_completa: true
obras_faltantes_relevantes: []     # informar quando cobertura_completa: false
afirmacao_original: "..."
formulacao_caridosa: "..."
veredito_geral: COMPATIVEL         # ver tabela abaixo
confianca: alta                    # alta | media | baixa
conceitos_envolvidos: [pluralidade-dos-mundos]
afirmacoes_atomicas:
  - id: A1
    enunciado: "..."
    tipo: doutrinaria              # doutrinaria | empirica | normativa | mista
    veredito: COMPATIVEL
    confianca: alta
    blocos_citados: [LE-q0172-2, LE-q0176-2]
    nos_citados: []                # opcional: IDs de Principio/Proposicao/Meta/Teorema
---
```

---

## 4. Vocabulários controlados

### Status permitidos por tipo

| Tipo | Status permitidos |
|---|---|
| `Proposicao` | `aceito`, `revisar`, `revogado` |
| `Conceito` | `aceito`, `revisar`, `obsoleto` |
| `Principio` | `aceito`, `revisar`, `revogado` |
| `Meta` | `aceito`, `conjectura`, `a_reverificar`, `revogado` |
| `Teorema` | `provado`, `conjectura`, `refutado`, `a_reverificar`, `obsoleto` |
| `Axioma` | `aceito`, `revogado` |
| `Premissa` | `aceito`, `refutado` |
| `Definicao` | `aceito`, `obsoleto` |

### Escopos (`scope`)

`logica`, `metafisica`, `doutrina`, `moral`, `mediunidade`, `empirico`, `epistemologia`, `antropologia`, `operacional`.

### Arestas tipadas (`relacoes[].tipo`)

| Tipo | Uso |
|---|---|
| `refina` | Especifica ou desdobra um nó mais amplo |
| `pressupoe` | Depende conceitualmente de outro nó |
| `confirma` | Outra questão ou obra reforça a mesma tese |
| `detalha` | Obra complementar (Nível 2) amplia sem contradizer Nível 1 |
| `revisa` | Revisão explícita feita pelo próprio Codificador em obra posterior |
| `tensao` | Divergência interpretativa ou tensão entre fontes |
| `contradiz` | Incompatibilidade lógica direta |
| `exemplifica` | Caso ilustrativo ou alegoria |
| `relacionado`, `distinto_de`, `subconceito_de`, `contrasta_com` | Relações entre `Conceito`s |

### Vereditos de verificação

| Veredito | Critério |
|---|---|
| `COMPATIVEL` | Decorre dos princípios/proposições ou harmoniza-se com eles |
| `COMPATIVEL_COM_RESSALVAS` | Compatível no núcleo, exigindo distinções/limites explícitos |
| `INCOMPATIVEL_DIRETO` | Nega diretamente uma proposição categórica (com citação literal) |
| `INCOMPATIVEL_DERIVADO` | Nega consequência lógica (explicitar cadeia e premissas de ponte) |
| `TENSAO` | Depende de interpretação, sentido do termo ou divergência entre fontes |
| `NAO_ABORDADO` | Silêncio da doutrina ou questão declarada incognoscível |
| `FORA_DO_ESCOPO` | Questão factual/empírica que compete à Ciência, não à doutrina |
| `COBERTURA_INSUFICIENTE` | A base atual ainda não ingeriu as obras necessárias para opinar |

### Regras de inferência (`Teorema.proof`)

`hipotese` (0), `premissa` (1), `definicao` (1), `modus_ponens` (2),
`modus_tollens` (2), `instanciacao` (1), `contraposicao` (1),
`silogismo_hipotetico` (2), `conjuncao` (2), `simplificacao` (1),
`aplicacao_esquema` (>= 2; recomenda campo `esquema`), `reducao_ao_absurdo` (2),
`contradicao` (2).

---

## 5. Invariantes verificados automaticamente

1. **IDs únicos e válidos** em todo o repositório (`conhecimento/` e `verificacoes/`).
2. **Trava anti-alucinação (Camada 0):** todo `bloco_id` citado em `Proposicao`, `Conceito`, `Meta` ou `Verificacao` deve existir em `fontes/*/*.jsonl`.
3. **Fidelidade literal:** em `Proposicao`, cada trecho de `citacao` (separado por `[...]`) deve ocorrer literalmente no texto do(s) bloco(s) citado(s).
4. **Suporte de Princípios:** todo `Principio` com `status: aceito` deve listar `suporte` não vazio, apontando apenas para nós `aceito`/`provado`.
5. **Coerência de arestas `contradiz`:** não pode haver aresta `contradiz` entre dois nós `aceito` do **mesmo nível de autoridade** (conflitos internos devem ter revisão ou ser modelados como `tensao`/revogação).
6. **Fechamento e aciclicidade de provas:** o grafo de `depends_on` é acíclico; `Teorema` só é `provado` se todas as dependências forem `aceito` ou `provado`; `depends_on` coincide exatamente com os IDs globais citados em `proof`; o último passo de `proof` coincide com `enunciado`.
7. **Propagação de revogação:** revogar um axioma ou proposição invalida automaticamente teoremas `provado` ou princípios `aceito` que dependam dele.
8. **Postura epistemológica:** "provado" ou "compatível" significa sempre **coerente relativamente à base doutrinária**, nunca prova absoluta de verdade na realidade.

---

## 6. Comandos

```bash
python3 ferramentas/verificar.py            # valida fontes, conhecimento e verificacoes
python3 ferramentas/verificar.py --estrito  # trata avisos como erros
python3 ferramentas/verificar.py --index    # regenera conhecimento/index.md
python3 ferramentas/verificar.py --dag      # exporta o grafo em Mermaid
python3 ferramentas/verificar.py --json     # relatório estruturado em JSON
```
