# Slices — Expansão das Camadas 0, 1–4, 5 e Robustez LLM

| Slice | Layer | Depends on | Scope | Spec refs |
| ----- | ----- | ---------- | ----- | --------- |
| S1 | knowledge | none | Fase 4b Onda 4: novos Conceitos, Proposições literais e Princípios (perdão/vingança, indulgência, amor aos inimigos, orgulho/humildade, egoísmo, caridade material vs. moral, animais e evolução, pluralidade dos mundos em ESE/AG) | Ponto 3 |
| S2 | data | none | Extração determinística da Camada 0 de `OP` (Obras Póstumas) e `QEE` (O que é o Espiritismo) com `ferramentas/extrair_apoio.py`, metadados/SHA-256 e `relatorio.txt` (sem tocar `fontes/LE/`) | Ponto 4 |
| S3 | data | none | Extração determinística da Camada 0 da `Revista Espírita` (1858–1869, `RE-1858`–`RE-1869`) via `ferramentas/extrair_re.py` em granularidade enxuta por artigo/fascículo, com `relatorio.txt` | Ponto 4 |
| S4 | knowledge | S1 | Camada 5: revisar e cruzar multi-obra `V01–V08` e criar `V09–V20` (obsessão/possessão, aborto, eutanásia, anjos/demônios, pena de morte, divórcio, fatalidade, superstição, adivinhação, prece, passe, desigualdade/propriedade) | Ponto 1 |
| S5 | backend/web | S2, S3, S4 | Robustez do motor LLM (`web/llm.py`: erros HTTP 401/403/404/429, prompt multi-obra, guardrails `M-ANTI-ALUCINACAO`), integração das novas obras (`OP`, `QEE`, `RE-*`) em `web/crivo.py` e UI (`index.html`/`app.js`), bateria de testes (`test_compilar.py`, `test_api.py`, `test_llm.py`) | Pontos 2, 4 |
| S6 | docs/qa | S5 | Atualizar `README.md`, `docs/decisoes.md`, `conhecimento/log.md`, regenerar `conhecimento/index.md` e `build/*`, rodar verificação estrita + suíte completa + revisão final | Todos |
| S7 | polish | S6 | Correção dos achados `REV-001`–`REV-005` + `REV-006`–`REV-010` de `review-r1.md` (incl. `x-goog-api-key`, normalização de modelo, mensagem 401 `AQ.`, `OP_PERGUNTA_RE`, artefato `"- -"`, `ordem < ?`, filtro `RE`, `subpergunta` em `app.js`) e registro da bateria Gemini live em `README.md`, `docs/decisoes.md` e `conhecimento/log.md` | Revisão r1, Ponto 2 |

## Notas de execução

- **Paralelismo inicial:** `S1`, `S2` e `S3` são completamente disjuntos e podem rodar em paralelo.
- **Segunda onda:** `S4` inicia assim que `S1` for integrado (para aproveitar os novos nós/proposições da Onda 4 também nos casos `V01–V20`, se útil).
- **Terceira onda:** `S5` inicia após `S2`, `S3` e `S4` integrados, atualizando filtros, regexes de `bloco_id`, prompts LLM e asserções de totais nos testes com os números exatos finais.
- **Bloqueio conhecido (não impede S1–S6 offline):** a chave `GEMINI_API_KEY` (`AQ.Ab8...`) e o modelo `gemini-4-hydrogen` em `.env` retornaram `HTTP 401 ACCESS_TOKEN_TYPE_UNSUPPORTED` em `generativelanguage.googleapis.com`. Testes contra LLM live ficam pendentes de chave/provedor válido do operador (ex.: AI Studio `AIza...` + `gemini-2.5-flash` ou Ollama local).
