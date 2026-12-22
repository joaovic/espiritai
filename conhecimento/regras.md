# Regras do bundle

Convenções para acumular conhecimento neste DAG.

## Estrutura

```
conhecimento/
  index.md          # gerado por ferramentas/verificar.py --index
  log.md            # histórico cronológico das revisões
  axiomas/          # E* (estruturais), R* (revelação)
  premissas/        # O* (ponte empírica)
  definicoes/       # D*
  teoremas/         # T*
  meta/             # M*, T5 (limites e afirmações meta-teóricas)
```

## Frontmatter

```yaml
type: Axioma | Premissa | Definicao | Teorema | Meta
id: E1                      # ^[A-Z][A-Z0-9_-]*$
title: "nome curto"
enunciado: "..."            # obrigatório em Teorema
status: aceito | provado | conjectura | refutado | a_reverificar | obsoleto
scope: logica | metafisica | doutrina | empirico | epistemologia | antropologia
source: "LE, P1, C1, q4"
depends_on: [E1, R2]
proof:                      # obrigatório para Teorema provado
  - afirma: "..."
    regra: modus_ponens
    de: [1, 2]              # nº do passo anterior ou ID global
```

## Tipos e status

| Tipo | Status permitidos |
|------|-------------------|
| Axioma | aceito, revogado |
| Premissa | aceito, refutado |
| Definicao | aceito |
| Teorema | provado, conjectura, refutado, a_reverificar, obsoleto |
| Meta | aceito, conjectura, a_reverificar |

## Regras de inferência

`hipotese` (0), `premissa` (1), `definicao` (1), `modus_ponens` (2),
`modus_tollens` (2), `instanciacao` (1), `contraposicao` (1),
`silogismo_hipotetico` (2), `conjuncao` (2), `simplificacao` (1),
`aplicacao_esquema` (>= 2), `reducao_ao_absurdo` (2), `contradicao` (2).

## Invariantes

1. Um teorema só é `provado` se todas as dependências forem `aceito` ou `provado`.
2. O DAG é acíclico.
3. `depends_on` é exatamente o conjunto de IDs globais citados na prova.
4. A conclusão (último passo) é igual ao `enunciado`.
5. Se um axioma é revogado, os descendentes não podem permanecer `provado`.
6. "Provado no sistema" não significa "verdadeiro na realidade": o sistema só garante a validade relativa aos axiomas aceitos.

## Comandos

```bash
python3 ferramentas/verificar.py          # valida o bundle
python3 ferramentas/verificar.py --index  # regenera index.md
python3 ferramentas/verificar.py --dag    # exporta o DAG em Mermaid
python3 ferramentas/verificar.py --json   # relatório em JSON
```
