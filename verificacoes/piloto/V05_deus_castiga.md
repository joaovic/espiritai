---
type: Verificacao
id: V05
titulo: "Deus castiga os pecadores"
data: "2026-12-22"
base_consultada: [LE]
cobertura_completa: true
afirmacao_original: "Deus castiga os pecadores."
formulacao_caridosa: "Deus impõe sofrimentos ou punições aos que infringem as leis morais."
veredito_geral: TENSAO
confianca: alta
conceitos_envolvidos: [castigo, punicao, lei-divina, causa-e-efeito, justica-divina, bondade-divina, livre-arbitrio]
afirmacoes_atomicas:
  - id: A1
    enunciado: "Deus emite sentenças arbitrárias ou age com cólera/vingança para punir pessoalmente cada erro humano."
    tipo: doutrinaria
    veredito: INCOMPATIVEL_DIRETO
    confianca: alta
    blocos_citados: [LE-q0964-2, LE-q1009-2, LE-q1009-15]
  - id: A2
    enunciado: "A violação das leis divinas traz sofrimento como consequência natural e educativa (frequentemente chamado, em sentido lato, de 'castigo' ou 'punição')."
    tipo: doutrinaria
    veredito: COMPATIVEL
    confianca: alta
    blocos_citados: [LE-q0964-2, LE-q0964-3, LE-q0975-2, LE-q1009-11]
---

# V05 — Deus castiga os pecadores

**Veredito geral:** `TENSAO` — depende diretamente do sentido atribuído a **"castigar"** (confiança: alta | base: `LE`, cobertura completa)

## 1. Por que o veredito é `TENSAO` (e não simplesmente sim ou não)

A própria obra usa palavras como *"punição"* e *"castigo"* (ex.: `LE-q0964`, `LE-q1009`), mas **redefine explicitamente** o conceito, rejeitando a imagem antropomórfica de um Deus vingativo ou arbitrário:

- **A1 (sentido antropomórfico/vingativo):** Deus julga com cólera e decreta castigos arbitrários contra os pecadores. → **`INCOMPATIVEL_DIRETO`**
- **A2 (sentido de lei natural e educativa):** Deus estabeleceu leis imutáveis; quem as infringe sofre a consequência natural de seus próprios atos, com finalidade exclusivamente educativa e reparadora. → **`COMPATIVEL`**

## 2. Evidências literais

1. **A punição é a consequência natural da infração da lei, não um decreto pessoal arbitrário (`LE-q0964-2`, voz: Espíritos, modalidade: categórica):**
   - “Deus tem suas leis a regerem todas as vossas ações. Se as violais, vossa é a culpa. Indubitavelmente, quando um homem comete um excesso qualquer, Deus não profere contra ele um julgamento, dizendo-lhe, por exemplo: Foste guloso, vou punir-te. Ele traçou um limite; as enfermidades e muitas vezes a morte são a conseqüência dos excessos. Eis aí a punição; é o resultado da infração da lei. Assim em tudo.”
2. **Responsabilidade do próprio agente (`LE-q0964-3`, voz: comentário de Kardec):**
   - "Se sofremos as conseqüências dessa violação, só nos devemos queixar de nós mesmos, que desse modo nos fazemos os causadores da nossa felicidade, ou da nossa infelicidade futuras."
3. **Finalidade exclusivamente educativa do "castigo" (`LE-q1009-11`, voz: Espíritos / assinatura: Paulo apóstolo):**
   - “Que é o castigo? A conseqüência natural, derivada desse falso movimento; uma certa soma de dores necessária a desgostá-lo da sua deformidade, pela experimentação do sofrimento. O castigo é o aguilhão que estimula a alma, pela amargura, a se dobrar sobre si mesma e a buscar o porto de salvação. O castigo só tem por fim a reabilitação, a redenção.”
4. **Rejeição do Deus vingativo (`LE-q1009-2`, voz: Espíritos / assinatura: Santo Agostinho):**
   - “Que os antigos tenham considerado o Senhor do Universo um Deus terrível, cioso e vingativo, concebe-se. Na ignorância em que se achavam, atribuíam à divindade as paixões dos homens. Esse, todavia, não é o Deus dos cristãos...”

## 3. Necessidades de esquema reveladas por este caso

- **Campo `sentido_doutrinario` vs `sentido_vulgar` nos Conceitos:** este é um caso clássico em que busca por palavras-chave falha se não houver desambiguação semântica. Palavras como *castigo*, *punição*, *alma*, *anjo*, *demônio*, *céu*, *inferno*, *milagre* aparecem no texto de Kardec com acepção redefinida.
- **Valor central do veredito `TENSAO`:** evita tanto o falso positivo (dizer "incompatível" ignorando que o LE usa o termo "castigo") quanto o falso negativo (dizer "compatível" validando a ideia de um Deus vingativo).
