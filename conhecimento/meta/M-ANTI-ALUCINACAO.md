---
type: Meta
id: M-ANTI-ALUCINACAO
title: "Rastreabilidade estrita e trava anti-alucinação"
enunciado: "Toda proposição e todo relatório de verificação só podem citar blocos literais existentes na Camada 0 e devem declarar explicitamente quando a cobertura da base for parcial"
status: aceito
scope: epistemologia
source: "EspiritAI — protocolo de verificação (verificacoes/piloto/README.md)"
---

# M-ANTI-ALUCINACAO — Rastreabilidade estrita e trava anti-alucinação

**Afirmação meta-teórica (operacional).** O EspiritAI separa rigorosamente:

1. **`NAO_ABORDADO`** — a própria doutrina é silenciosa ou declara o assunto
   incognoscível (ex.: eternidade da matéria em `LE-q0021-2`).
2. **Cobertura parcial (`cobertura_completa: false` / `COBERTURA_INSUFICIENTE`)**
   — a obra que trata diretamente do tema ainda não foi ingerida em `fontes/`.

**Regras impostas pelo verificador (`ferramentas/verificar.py`):**

- Nenhum `bloco_id` pode ser citado sem existir em `fontes/*/*.jsonl`.
- Toda `Proposicao.citacao` é validada como subcadeia literal do(s) bloco(s)
  referenciado(s).
- Modelos de linguagem que operarem o motor de checagem nunca podem citar de
  memória obras que ainda não estejam na Camada 0.
