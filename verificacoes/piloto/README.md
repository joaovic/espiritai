# Piloto de Verificação — Fase 1

Experimento prático com **8 afirmações reais** avaliadas exclusivamente contra a
Camada 0 já extraída (*O Livro dos Espíritos*, `fontes/LE/`), antes de fechar o
novo esquema da Camada 1–3 (`conhecimento/`).

O objetivo do piloto foi responder na prática: **quais campos, relações,
vereditos e travas anti-alucinação o sistema precisa de verdade?**

---

## 1. Resumo dos 8 casos

| ID | Afirmação testada | Veredito geral | Cobertura (`LE`) | Arquivo |
|---|---|---|---|---|
| **V01** | Espíritos humanos podem reencarnar em corpos de animais | `INCOMPATIVEL_DIRETO` | Completa | [V01_metempsicose.md](V01_metempsicose.md) |
| **V02** | Existe um inferno físico com penas eternas para os pecadores | `INCOMPATIVEL_DIRETO` | Completa | [V02_inferno_eterno.md](V02_inferno_eterno.md) |
| **V03** | Eu posso ser um alienígena? *(Espírito que evoluiu em outros mundos e continua na Terra)* | `COMPATIVEL` *(com ressalvas)* | Completa (Nível 1) | [V03_espirito_outros_mundos.md](V03_espirito_outros_mundos.md) |
| **V04** | O suicídio é uma forma eficaz de encerrar o sofrimento | `INCOMPATIVEL_DIRETO` | Completa | [V04_suicidio_encerra_sofrimento.md](V04_suicidio_encerra_sofrimento.md) |
| **V05** | Deus castiga os pecadores | `TENSAO` | Completa | [V05_deus_castiga.md](V05_deus_castiga.md) |
| **V06** | Um médium pode cobrar dinheiro pelas consultas mediúnicas | `INCOMPATIVEL_DERIVADO` | **Parcial** *(faltam `LM`, `ESE`)* | [V06_medium_cobrar_consulta.md](V06_medium_cobrar_consulta.md) |
| **V07** | A matéria existe desde toda a eternidade, assim como Deus | `NAO_ABORDADO` *(incognoscível)* / `INCOMPATIVEL_DIRETO` *(se independente de Deus)* | Completa | [V07_materia_eterna.md](V07_materia_eterna.md) |
| **V08** | A Terra foi criada literalmente em seis dias há cerca de 6 mil anos | `FORA_DO_ESCOPO` *(fato empírico)* + `INCOMPATIVEL_DIRETO` *(literalismo anticientífico)* | Completa | [V08_idade_da_terra_e_ciencia.md](V08_idade_da_terra_e_ciencia.md) |

---

## 2. O que o piloto revelou para o esquema (Fase 2)

Rodar casos reais contra o texto literal expôs **6 requisitos concretos** que
devem guiar a especificação da Fase 2 e a arquitetura do aplicativo:

1. **Veredito por afirmação atômica, não só por texto inteiro** (`V02`, `V03`, `V07`, `V08`):
   - Quase toda frase real contém 2 ou 3 afirmações distintas que podem receber vereditos diferentes (ex.: `V07` mistura uma tese incognoscível com uma tese incompatível; `V08` mistura uma questão empírica com uma postura epistemológica).
   - O esquema de `Verificacao` precisa de `afirmacoes_atomicas[]` + `veredito_geral`.

2. **Separação explícita entre "doutrina não sabe" e "obra ainda não está na base"** (`V06` vs. `V07`):
   - Em `V07`, a própria doutrina diz *"Só Deus o sabe"* (`LE-q0021-2`) → `NAO_ABORDADO` (`motivo: incognoscivel`).
   - Em `V06`, o LE traz apenas o princípio geral do desinteresse (`LE-prolegomenos`, `LE-q0897`), enquanto a fonte direta está em *LM* e *ESE* (ainda não ingeridos).
   - **Regra anti-alucinação obrigatória:** toda verificação declara `base_consultada`, `cobertura_completa` e `obras_faltantes_relevantes`, e **só pode citar `bloco_id` existentes em `fontes/`**.

3. **Citação no nível do bloco (`bloco_id`), não apenas da questão** (`V02`, `V05`, `V08`):
   - Questões extensas como `LE-q1009` (18 blocos, 4 assinaturas espirituais + comentários de Kardec) ou `LE-q0613` (proposições categóricas + limites epistemológicos na mesma questão) exigem apontar `LE-q1009-11`, não apenas `LE-q1009`.
   - Para o aplicativo web/mobile, isso permite abrir a questão já destacando o parágrafo exato.

4. **Glossário de Conceitos precisa de `termos_populares` e `sentido_doutrinario` vs `sentido_vulgar`** (`V01`, `V03`, `V05`):
   - Usuários perguntam usando *"alienígena"*, *"castigo"*, *"carma"*, *"inferno"* — palavras ausentes ou redefinidas em Kardec.
   - Sem sinônimos populares e sem contraste entre sentido vulgar e sentido doutrinário, a busca perde passagens certas (`V03`) ou gera falsos positivos (`V05`).

5. **Campos `condicoes` e `ressalvas` nas Proposições e Princípios** (`V03`, `V04`, `V01`):
   - Quase todo princípio doutrinário relevante tem condições (ex.: `V04` distingue ato voluntário de perturbação mental; `V03` distingue transmigração em missão de retrogradação e ressalva `LE-q0176-6` sobre inutilidade de buscar indícios).

6. **Rastreio explícito de fronteira entre Nível 1 (Kardec) e Nível 2 (obras complementares)** (`V03`):
   - Ao responder sobre Espíritos vindos de outros mundos, é essencial deixar claro o que já está em Kardec (`LE-q0172`–`q0178`) versus narrativas específicas de obras posteriores (ex.: Capela em Emmanuel, Nível 2) ou correntes externas (*starseeds*).
