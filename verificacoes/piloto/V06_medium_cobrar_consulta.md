---
type: Verificacao
id: V06
titulo: "Um médium pode cobrar dinheiro pelas consultas mediúnicas"
data: "2026-12-22"
base_consultada: [LE]
cobertura_completa: false
obras_faltantes_relevantes: [LM, ESE]
afirmacao_original: "Um médium pode cobrar dinheiro pelas consultas mediúnicas."
formulacao_caridosa: "É coerente com os princípios espíritas que um médium cobre remuneração financeira para exercer sua faculdade mediúnica em consultas."
veredito_geral: INCOMPATIVEL_DERIVADO
confianca: media
conceitos_envolvidos: [mediunidade, desinteresse, caridade, interesse-pessoal, charlatanismo]
afirmacoes_atomicas:
  - id: A1
    enunciado: "O exercício de faculdades espirituais em benefício do próximo pode ter finalidade de ganho material/interesse pessoal sem perder a assistência dos Bons Espíritos."
    tipo: doutrinaria
    veredito: INCOMPATIVEL_DERIVADO
    confianca: media
    blocos_citados: [LE-prolegomenos-16, LE-q0897-2, LE-q0895-2, LE-q0556-2]
---

# V06 — Um médium pode cobrar dinheiro pelas consultas mediúnicas

**Veredito geral:** `INCOMPATIVEL_DERIVADO` *(base parcial: apenas `LE`; cobertura incompleta — faltam `LM` e `ESE`)* (confiança na base atual: média)

> [!NOTE]
> **Alerta de cobertura da base:** a base atual contém apenas *O Livro dos Espíritos* (`LE`). A disciplina específica sobre a prática mediúnica gratuita e a exploração mercantil da mediunidade é tratada diretamente em obras ainda não ingeridas (*O Livro dos Médiuns* e *O Evangelho segundo o Espiritismo*). Conforme o protocolo anti-alucinação, este relatório cita **exclusivamente** textos presentes em `fontes/LE/`.

## 1. Análise na base atual (`LE`)

*O Livro dos Espíritos* não possui um capítulo dedicado à regulamentação da prática mediúnica nem responde explicitamente à pergunta sobre cobrança por consultas. Contudo, os princípios morais explícitos na obra já estabelecem uma **incompatibilidade derivada** com o uso interesseiro da assistência espiritual:

1. **Assistência dos Bons Espíritos condicionada ao desinteresse (`LE-prolegomenos`, voz: Espíritos, modalidade: categórica):**
   - “Lembra-te de que os Bons Espíritos só dispensam assistência aos que servem a Deus com humildade e desinteresse e que repudiam a todo aquele que busca na senda do Céu um degrau para conquistar as coisas da Terra; que se afastam do orgulhoso e do ambicioso.”
2. **O bem deve ser praticado com desinteresse (`LE-q0897-2`, voz: Espíritos):**
   - “O bem deve ser feito caritativamente, isto é, com desinteresse.”
3. **O interesse pessoal compromete o mérito moral (`LE-q0895-2` e `LE-q0895-3`, voz: Espíritos):**
   - “O interesse pessoal. Freqüentemente, as qualidades morais são como, num objeto de cobre, a douradura que não resiste à pedra de toque.”
   - “O apego às coisas materiais constitui sinal notório de inferioridade...”
4. **Alerta contra exploração interesseira da credulidade (`LE-q0556-2`, voz: Espíritos):**
   - “Importa desconfiar também das narrativas interesseiras, que costumam fazer os que exploram, em seu proveito, a credulidade alheia.”

### Cadeia inferencial (com premissa de ponte explícita)

- **Premissa doutrinária 1 (`LE-prolegomenos`):** os Bons Espíritos só assistem os que servem com desinteresse e repudiam quem usa a obra espiritual para conquistar vantagens materiais.
- **Premissa doutrinária 2 (`LE-q0897-2`):** fazer o bem exige desinteresse.
- **Premissa de ponte (operacional):** cobrar dinheiro por consultas mediúnicas subordina o exercício espiritual ao interesse material/remuneração.
- **Conclusão derivada:** a prática é incoerente com os princípios do LE (e o veredito deverá ser promovido a `INCOMPATIVEL_DIRETO` com confiança `alta` assim que `LM` e `ESE` forem incorporados à Camada 0).

## 2. Necessidades de esquema reveladas por este caso (crítico!)

Este caso revelou uma distinção indispensável que não estava prevista na versão inicial dos vereditos:

- **`cobertura_completa: true | false`** e **`base_consultada: [...]`**: o sistema precisa separar **silêncio da doutrina** (`NAO_ABORDADO`, como no Caso V07) de **ausência da obra relevante na base ainda em construção** (`cobertura_completa: false`, ou veredito `COBERTURA_INSUFICIENTE`).
- **Regra anti-alucinação no motor do app:** nunca citar de memória uma obra que ainda não está em `fontes/`. Quando a obra faltar, declarar explicitamente quais obras do cânone ainda não foram ingeridas.
