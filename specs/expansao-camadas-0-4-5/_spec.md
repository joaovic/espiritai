# Spec — Expansão das Camadas 0, 1–4, 5 e Robustez LLM (Crivarium)

**Origem:** solicitação do operador em 2026-12-22 para executar os pontos 1 a 4 do roadmap do Crivarium usando `spec_conductor` (`google/gemini-helium`) e slices em `google/gemini-4-hydrogen`.
**Base atual:** `main` em `7506284` (`345` nós, `1.297` arestas compiladas, `11.675` blocos em `LE`, `LM`, `ESE`, `CI`, `AG`, `8` verificações `V01–V08`, `29/29` testes passando).

## Objetivo

Consolidar o Crivarium em quatro frentes coordenadas:

1. **Ponto 1 — Camada 5 (Casos de Verificação auditados):** revisar e cruzar multi-obra `V01–V08` e criar `V09–V20` cobrindo os principais temas das Ondas 2 e 3.
2. **Ponto 2 — Motor LLM e bateria de testes no Crivo:** auditar e endurecer `web/llm.py` (diagnóstico claro de erros HTTP 401/403/404, suporte seguro a configuração alternativa, refinamento do prompt e das travas `M-ANTI-ALUCINACAO`), e criar bateria de regressão/adversarial offline cobrindo `V01–V20` e casos sem cobertura.
   - *Bloqueio externo observado na inspeção inicial:* o `.env` local contém `GEMINI_API_KEY` (prefixo `AQ.Ab8`, formato não aceito pela API AI Studio) e `CRIVARIUM_LLM_MODEL=gemini-4-hydrogen`, resultando em `HTTP 401 ACCESS_TOKEN_TYPE_UNSUPPORTED` em `generativelanguage.googleapis.com`. Nenhuma chave deve ser exposta, alterada ou gravada em logs/commits. Testes reais contra API live aguardam credencial/provedor válido (ex.: chave AI Studio `AIza...` com `gemini-2.5-flash` ou Ollama local).
3. **Ponto 3 — Fase 4b Onda 4 (lacunas do Pentateuco):** ampliar `conhecimento/` (Conceitos, Proposições literais e Princípios consolidados) com temas centrais ainda ausentes no Pentateuco: perdão/vingança, indulgência, amor aos inimigos, orgulho/humildade, egoísmo, caridade material vs. moral, animais e evolução (`LE` P2C11 / `AG`), e aprofundamento da pluralidade dos mundos habitados em `ESE`/`AG`.
4. **Ponto 4 — Ampliação da Camada 0 (acervo de apoio de Allan Kardec):** extrair deterministicamente *Obras Póstumas* (`OP`, 373 p., Guillon Ribeiro) e *O que é o Espiritismo* (`QEE`, 217 p., FEB/Reformador 1884) e planejar/extrair a *Revista Espírita* (1858–1869, 12 volumes anuais `RE-1858`–`RE-1869`, trad. Evandro Noleto Bezerra), mantendo contratos JSONL/MD/SQLite compatíveis com `ferramentas/verificar.py` e `ferramentas/compilar.py`.
   - **Decisão conservadora sobre `LE`:** `fontes/LE/` atual (Guillon Ribeiro, 338 p.) **não** será reextraído in-place nesta rodada para evitar quebras de correspondência literal nas 208 proposições e casos `V01–V08` existentes. A reextração do `LE` FEB 2026 (528 p.) fica como trabalho futuro separado com diff controlado.

## Critérios de aceitação

- **`ferramentas/verificar.py --estrito --index`:** `0` erros e `0` avisos sobre todas as camadas (`fontes/`, `conhecimento/`, `verificacoes/`).
- **`ferramentas/compilar.py`:** gera `build/crivarium.db` e `build/grafo.json` sem erros de FK ou integridade (`PRAGMA integrity_check = ok`, `PRAGMA foreign_key_check = []`).
- **Camada 5 (`verificacoes/piloto/`):**
  - `V01–V08` revisados com cruzamento multi-obra (`LM`, `ESE`, `CI`, `AG` onde pertinente) e `base_consultada`/`cobertura_completa` coerentes;
  - `V09–V20` (12 novos casos) cobrindo obsessão/possessão, aborto, eutanásia, anjos/demônios, pena de morte, divórcio/casamento, fatalidade/destino, superstições/talismãs, adivinhação/futuro, prece, passe/magnetismo e desigualdade social/propriedade;
  - toda citação literal em `V01–V20` verificada contra `fontes/` e sem respostas isoladas sem pergunta original.
- **Camadas 1–3 (Onda 4):**
  - novos Conceitos (`C-*`), Proposições literais (`P-*`) e Princípios consolidados (`PR-*`) cobrindo perdão/vingança, indulgência, amor aos inimigos, orgulho/humildade, egoísmo, caridade material vs. moral, animais e evolução, e pluralidade dos mundos habitados (`ESE`/`AG`);
  - 100% das citações literais validadas por `verificar.py --estrito`.
- **Camada 0 (`OP`, `QEE`, `RE-*`):**
  - extrator determinístico reutilizável (em `ferramentas/`) gerando `fonte.json`, `estrutura.json`, `<obra>.jsonl`, `textos.jsonl`, `itens/*.md`, `textos/*.md` e `relatorio.txt`;
  - `OP`, `QEE` e `RE-1858`–`RE-1869` extraídos com auditoria registrada em `relatorio.txt` (zero ou mínimo de anomalias explicadas), integrados ao `compilar.py` e ao filtro de obras na API/UI (`web/crivo.py`, `web/static/index.html`, `web/static/app.js`);
  - `fontes/LE/` preservado intacto (zero regressão nas citações existentes).
- **Motor LLM e testes (`web/llm.py`, `web/test_llm.py`, `web/test_api.py`, `ferramentas/test_compilar.py`):**
  - tratamento claro de erros HTTP 401/403/404/429 (sem expor chaves/tokens), suporte consistente a `OP`/`QEE`/`RE-*` nos prompts e na detecção de `bloco_id` no frontend;
  - bateria automatizada cobrindo guardrails `M-ANTI-ALUCINACAO`, casos adversariais (IDs inventados, veredito sem citação, JSON malformado, resposta sem pergunta) e triagem/matching de `V01–V20`;
  - todos os testes (`python3 -m unittest discover ferramentas` e `python3 -m unittest web/test_api.py web/test_llm.py`) e `node --check web/static/app.js` passando;
  - `docs/decisoes.md`, `README.md`, `conhecimento/log.md` e `conhecimento/index.md` atualizados.
- **Revisão independente:** pelo menos um `reviewer` read-only sobre o diff integrado antes do relatório final.

## Fora de escopo

- Reextração in-place de `fontes/LE/` (edição FEB 2026 de 528 p.).
- Alteração/exposição de credenciais em `.env` ou chamadas pagas a APIs externas sem chave válida do operador.
- Migração para PostgreSQL + `pgvector` (Fase 5c) ou empacotamento mobile.
- Alteração dos PDFs em `fontes/pdf/` (permanecem fora do git).
