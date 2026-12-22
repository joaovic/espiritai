# Casos de Verificação (Camada 5 — `V01`–`V20`)

Catálogo auditado com **20 afirmações reais** avaliadas contra a Camada 0
(*Pentateuco*: `LE`, `LM`, `ESE`, `CI`, `AG`; e apoio histórico do Codificador: `OP`, `QEE`),
vinculadas aos Conceitos (`C-*`), Proposições (`P-*`), Princípios (`PR-*`) e Meta-princípios (`M-*`)
de `conhecimento/`.

Os casos `V01`–`V08` nasceram no piloto da Fase 1 (originalmente apenas sobre `LE`) e foram
revisados com cruzamento multi-obra; os casos `V09`–`V20` foram adicionados na expansão da
Camada 5 cobrindo os principais temas das Ondas 2 e 3.

---

## 1. Catálogo completo (`V01`–`V20`)

| ID | Afirmação testada | Veredito geral | Base consultada | Arquivo |
|---|---|---|---|---|
| **V01** | Espíritos humanos podem reencarnar em corpos de animais | `INCOMPATIVEL_DIRETO` | `LE`, `AG`, `QEE` | [V01_metempsicose.md](V01_metempsicose.md) |
| **V02** | Existe um inferno físico com penas eternas para os pecadores | `INCOMPATIVEL_DIRETO` | `LE`, `CI`, `ESE`, `QEE` | [V02_inferno_eterno.md](V02_inferno_eterno.md) |
| **V03** | Eu posso ser um alienígena? *(Espírito que evoluiu em outros mundos e continua na Terra)* | `COMPATIVEL` | `LE`, `ESE`, `AG` | [V03_espirito_outros_mundos.md](V03_espirito_outros_mundos.md) |
| **V04** | O suicídio é uma forma eficaz de encerrar o sofrimento | `INCOMPATIVEL_DIRETO` | `LE`, `ESE`, `CI` | [V04_suicidio_encerra_sofrimento.md](V04_suicidio_encerra_sofrimento.md) |
| **V05** | Deus castiga os pecadores | `TENSAO` | `LE`, `ESE`, `CI` | [V05_deus_castiga.md](V05_deus_castiga.md) |
| **V06** | Um médium pode cobrar dinheiro pelas consultas mediúnicas | `INCOMPATIVEL_DIRETO` | `LE`, `LM`, `ESE`, `CI`, `QEE` | [V06_medium_cobrar_consulta.md](V06_medium_cobrar_consulta.md) |
| **V07** | A matéria existe desde toda a eternidade, assim como Deus | `NAO_ABORDADO` *(incognoscível)* / `INCOMPATIVEL_DIRETO` *(se independente de Deus)* | `LE`, `AG`, `OP` | [V07_materia_eterna.md](V07_materia_eterna.md) |
| **V08** | A Terra foi criada literalmente em seis dias há cerca de 6 mil anos | `INCOMPATIVEL_DIRETO` *(+ `FORA_DO_ESCOPO` para idade empírica)* | `LE`, `AG`, `QEE` | [V08_idade_da_terra_e_ciencia.md](V08_idade_da_terra_e_ciencia.md) |
| **V09** | A obsessão é possessão demoníaca definitiva contra a vontade e só se cura com exorcismo | `INCOMPATIVEL_DIRETO` | `LE`, `LM`, `AG`, `OP` | [V09_obsessao_possessao.md](V09_obsessao_possessao.md) |
| **V10** | O aborto provocado é moralmente neutro, sem consequências para o Espírito | `INCOMPATIVEL_DIRETO` | `LE` | [V10_aborto.md](V10_aborto.md) |
| **V11** | A eutanásia é lícita para abreviar sofrimentos considerados inevitáveis | `INCOMPATIVEL_DIRETO` | `LE`, `ESE` | [V11_eutanasia.md](V11_eutanasia.md) |
| **V12** | Anjos foram criados perfeitos à parte, e demônios são seres eternamente maus | `INCOMPATIVEL_DIRETO` | `LE`, `CI`, `QEE` | [V12_anjos_e_demonios.md](V12_anjos_e_demonios.md) |
| **V13** | A pena de morte é exigência eterna da justiça divina aplicada pelos homens | `INCOMPATIVEL_DIRETO` | `LE`, `CI`, `QEE` | [V13_pena_de_morte.md](V13_pena_de_morte.md) |
| **V14** | A indissolubilidade absoluta do casamento é lei divina e o divórcio é ilícito | `INCOMPATIVEL_DIRETO` | `LE`, `ESE` | [V14_casamento_e_divorcio.md](V14_casamento_e_divorcio.md) |
| **V15** | Tudo na vida está escrito por destino fatal e imutável, sem livre-arbítrio | `INCOMPATIVEL_DIRETO` | `LE`, `ESE`, `AG` | [V15_fatalidade_e_livre_arbitrio.md](V15_fatalidade_e_livre_arbitrio.md) |
| **V16** | Amuletos, talismãs e astros têm poder sobrenatural sobre Espíritos e destino | `INCOMPATIVEL_DIRETO` | `LE`, `LM`, `OP` | [V16_supersticoes_e_talismas.md](V16_supersticoes_e_talismas.md) |
| **V17** | A mediunidade serve para adivinhar o futuro pessoal com datas exatas | `INCOMPATIVEL_DIRETO` | `LE`, `LM`, `CI`, `AG` | [V17_adivinhacao_e_futuro.md](V17_adivinhacao_e_futuro.md) |
| **V18** | A prece é útil e eficaz para auxiliar a si mesmo, aos vivos e aos mortos | `COMPATIVEL_COM_RESSALVAS` | `LE`, `ESE` | [V18_prece_eficacia.md](V18_prece_eficacia.md) |
| **V19** | O passe atua por leis naturais dos fluidos e pode ser potencializado por bons Espíritos | `COMPATIVEL` | `LM`, `AG`, `OP` | [V19_passe_e_magnetismo.md](V19_passe_e_magnetismo.md) |
| **V20** | A desigualdade social é lei eterna de Deus e a propriedade dá direito absoluto | `INCOMPATIVEL_DIRETO` | `LE`, `ESE` | [V20_desigualdade_e_propriedade.md](V20_desigualdade_e_propriedade.md) |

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
