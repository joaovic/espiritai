#!/usr/bin/env python3
"""Testes unitários do verificador do EspiritAI (ferramentas/verificar.py).

Uso:
    python3 -m unittest ferramentas/test_verificar.py -v
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verificar as v  # noqa: E402


def escrever(caminho: Path, conteudo: str):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(conteudo.lstrip("\n"), encoding="utf-8")


def montar_workspace_valido(raiz: Path):
    """Cria um mini-repositório válido cobrindo todas as camadas (0 a 5)."""
    le = [
        {
            "id": "LE-q0013",
            "obra": "LE",
            "questao": 13,
            "blocos": [
                {
                    "id": "LE-q0013-3",
                    "tipo": "comentario",
                    "texto": "Deus é eterno. Se tivesse tido princípio, teria saído do nada.",
                },
                {
                    "id": "LE-q0013-4",
                    "tipo": "comentario",
                    "texto": "É imutável. Se estivesse sujeito a mudanças, as leis que regem o Universo nenhuma estabilidade teriam.",
                },
            ],
        },
        {
            "id": "LE-q0612",
            "obra": "LE",
            "questao": 612,
            "blocos": [
                {
                    "id": "LE-q0612-2",
                    "tipo": "resposta",
                    "texto": "“Isso seria retrogradar e o Espírito não retrograda. O rio não remonta à sua nascente.”",
                }
            ],
        },
    ]
    escrever(raiz / "fontes/LE/le.jsonl", "\n".join(json.dumps(x, ensure_ascii=False) for x in le) + "\n")

    escrever(
        raiz / "conhecimento/conceitos/C-DEUS.md",
        """
---
type: Conceito
id: C-DEUS
title: "Deus"
enunciado: "Inteligência suprema, causa primária de todas as coisas"
termos_populares: ["Criador", "Divindade"]
blocos_referencia: [LE-q0013-3]
status: aceito
scope: metafisica
---
# C-DEUS
""",
    )

    escrever(
        raiz / "conhecimento/proposicoes/P-LE-0013-A.md",
        """
---
type: Proposicao
id: P-LE-0013-A
title: "Eternidade de Deus"
enunciado: "Deus é eterno"
citacao: "Deus é eterno. [...] teria saído do nada."
fonte:
  obra: LE
  nivel: 1
  bloco_id: LE-q0013-3
  questao: 13
voz: comentario_kardec
modalidade: categorica
polaridade: afirma
conceitos: [C-DEUS]
status: aceito
scope: metafisica
---
# P-LE-0013-A
""",
    )

    escrever(
        raiz / "conhecimento/principios/PR-ETERNIDADE-DEUS.md",
        """
---
type: Principio
id: PR-ETERNIDADE-DEUS
title: "Deus é eterno"
enunciado: "Deus não teve princípio nem terá fim"
nivel_autoridade: 1
suporte: [P-LE-0013-A]
conceitos: [C-DEUS]
incompativel_com:
  - tese: "Deus um dia deixará de existir"
    tipo: contradicao_direta
status: aceito
scope: metafisica
---
# PR-ETERNIDADE-DEUS
""",
    )

    escrever(
        raiz / "verificacoes/V01.md",
        """
---
type: Verificacao
id: V01
titulo: "Teste de eternidade"
data: "2026-12-22"
base_consultada: [LE]
cobertura_completa: true
afirmacao_original: "Deus deixará de existir."
veredito_geral: INCOMPATIVEL_DIRETO
confianca: alta
afirmacoes_atomicas:
  - id: A1
    enunciado: "Deus terá fim."
    tipo: doutrinaria
    veredito: INCOMPATIVEL_DIRETO
    confianca: alta
    blocos_citados: [LE-q0013-3]
    nos_citados: [PR-ETERNIDADE-DEUS, P-LE-0013-A]
---
# V01
Baseado em `LE-q0013-3`.
""",
    )


class TestVerificadorEspiritAI(unittest.TestCase):
    def test_repositorio_real_sem_erros(self):
        res = v.verificar(v.RAIZ)
        self.assertEqual(res["erros"], [], f"Erros no repositório real: {res['erros']}")
        self.assertEqual(res["avisos"], [], f"Avisos no repositório real: {res['avisos']}")
        self.assertIn("LE", res["obras"])
        self.assertGreater(len(res["blocos"]), 3000)
        self.assertGreaterEqual(len(res["verificacoes"]), 8)

    def test_workspace_valido_sem_erros_nem_avisos(self):
        with tempfile.TemporaryDirectory() as td:
            raiz = Path(td)
            montar_workspace_valido(raiz)
            res = v.verificar(raiz)
            self.assertEqual(res["erros"], [])
            self.assertEqual(res["avisos"], [])

    def test_bloqueia_bloco_alucinado_em_proposicao(self):
        with tempfile.TemporaryDirectory() as td:
            raiz = Path(td)
            montar_workspace_valido(raiz)
            p = raiz / "conhecimento/proposicoes/P-LE-0013-A.md"
            p.write_text(p.read_text(encoding="utf-8").replace("LE-q0013-3", "LE-q9999-1"), encoding="utf-8")
            res = v.verificar(raiz)
            self.assertTrue(any("bloco_id inexistente" in e for e in res["erros"]), res["erros"])

    def test_bloqueia_citacao_adulterada_em_proposicao(self):
        with tempfile.TemporaryDirectory() as td:
            raiz = Path(td)
            montar_workspace_valido(raiz)
            p = raiz / "conhecimento/proposicoes/P-LE-0013-A.md"
            p.write_text(
                p.read_text(encoding="utf-8").replace(
                    "Deus é eterno. [...] teria saído do nada.",
                    "Deus foi criado pelo acaso cósmico.",
                ),
                encoding="utf-8",
            )
            res = v.verificar(raiz)
            self.assertTrue(any("não confere literalmente" in e for e in res["erros"]), res["erros"])

    def test_bloqueia_bloco_alucinado_em_verificacao_frontmatter_e_corpo(self):
        with tempfile.TemporaryDirectory() as td:
            raiz = Path(td)
            montar_workspace_valido(raiz)
            vf = raiz / "verificacoes/V01.md"
            txt = vf.read_text(encoding="utf-8")
            vf.write_text(
                txt.replace("blocos_citados: [LE-q0013-3]", "blocos_citados: [LE-q0013-99]")
                .replace("Baseado em `LE-q0013-3`.", "Baseado em `LE-q0013-88`."),
                encoding="utf-8",
            )
            res = v.verificar(raiz)
            self.assertTrue(any("LE-q0013-99" in e for e in res["erros"]), res["erros"])
            self.assertTrue(any("LE-q0013-88" in e for e in res["erros"]), res["erros"])

    def test_contradiz_mesmo_nivel_erro_mas_niveis_diferentes_permitido(self):
        with tempfile.TemporaryDirectory() as td:
            raiz = Path(td)
            montar_workspace_valido(raiz)
            # Segunda proposição nível 1 contradizendo P-LE-0013-A -> ERRO
            escrever(
                raiz / "conhecimento/proposicoes/P-LE-0013-B.md",
                """
---
type: Proposicao
id: P-LE-0013-B
title: "Imutabilidade"
enunciado: "Deus é imutável"
citacao: "É imutável."
fonte: { obra: LE, nivel: 1, bloco_id: LE-q0013-4 }
voz: comentario_kardec
modalidade: categorica
polaridade: afirma
conceitos: [C-DEUS]
relacoes:
  - tipo: contradiz
    alvo: P-LE-0013-A
status: aceito
scope: metafisica
---
""",
            )
            res = v.verificar(raiz)
            self.assertTrue(any("mesmo nível" in e for e in res["erros"]), res["erros"])

            # Alterando para nível 2 (obra complementar vs Kardec) -> permitido
            p2 = raiz / "conhecimento/proposicoes/P-LE-0013-B.md"
            p2.write_text(p2.read_text(encoding="utf-8").replace("nivel: 1", "nivel: 2"), encoding="utf-8")
            res2 = v.verificar(raiz)
            self.assertEqual(res2["erros"], [])

    def test_principio_sem_suporte_ou_com_suporte_revogado_falha(self):
        with tempfile.TemporaryDirectory() as td:
            raiz = Path(td)
            montar_workspace_valido(raiz)
            p = raiz / "conhecimento/proposicoes/P-LE-0013-A.md"
            p.write_text(p.read_text(encoding="utf-8").replace("status: aceito", "status: revogado"), encoding="utf-8")
            res = v.verificar(raiz)
            self.assertTrue(any("suportado por P-LE-0013-A" in e for e in res["erros"]), res["erros"])

            pr = raiz / "conhecimento/principios/PR-ETERNIDADE-DEUS.md"
            pr.write_text(pr.read_text(encoding="utf-8").replace("suporte: [P-LE-0013-A]", "suporte: []"), encoding="utf-8")
            res2 = v.verificar(raiz)
            self.assertTrue(any("ao menos um nó em 'suporte'" in e for e in res2["erros"]), res2["erros"])

    def test_avisos_de_qualidade_conceito_orfao_e_cobertura_parcial(self):
        with tempfile.TemporaryDirectory() as td:
            raiz = Path(td)
            montar_workspace_valido(raiz)
            escrever(
                raiz / "conhecimento/conceitos/C-ORFAO.md",
                """
---
type: Conceito
id: C-ORFAO
title: "Conceito órfão"
enunciado: "Nenhum nó o referencia"
status: aceito
scope: doutrina
---
""",
            )
            vf = raiz / "verificacoes/V01.md"
            vf.write_text(
                vf.read_text(encoding="utf-8").replace("cobertura_completa: true", "cobertura_completa: false"),
                encoding="utf-8",
            )
            res = v.verificar(raiz)
            self.assertEqual(res["erros"], [])
            self.assertTrue(any("C-ORFAO" in a for a in res["avisos"]), res["avisos"])
            self.assertTrue(any("obras_faltantes_relevantes" in a for a in res["avisos"]), res["avisos"])

    def test_ciclo_no_dag(self):
        with tempfile.TemporaryDirectory() as td:
            raiz = Path(td)
            montar_workspace_valido(raiz)
            escrever(
                raiz / "conhecimento/meta/M-A.md",
                """
---
type: Meta
id: M-A
title: "A"
enunciado: "A"
depends_on: [M-B]
status: aceito
scope: epistemologia
---
""",
            )
            escrever(
                raiz / "conhecimento/meta/M-B.md",
                """
---
type: Meta
id: M-B
title: "B"
enunciado: "B"
depends_on: [M-A]
status: aceito
scope: epistemologia
---
""",
            )
            res = v.verificar(raiz)
            self.assertTrue(any("ciclo no DAG" in e for e in res["erros"]), res["erros"])


if __name__ == "__main__":
    unittest.main()
