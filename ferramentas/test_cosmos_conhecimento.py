#!/usr/bin/env python3
"""Testes das 6 proposições cosmológicas de Nível 1 (Sinfonia das Moradas — S1).

Cobre UT-001 e UT-002 de `_tests.md`.

Uso:
    python3 -m unittest ferramentas/test_cosmos_conhecimento.py -v
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verificar as v  # noqa: E402

NOVAS_PROPOSICOES = {
    "P-LE-0080-A": {
        "obra": "LE",
        "blocos": ["LE-q0080-2"],
        "questao": 80,
        "voz": "espiritos",
        "assinatura": None,
        "modalidade": "categorica",
        "polaridade": "afirma",
        "conceitos": ["C-CRIACAO", "C-ESPIRITO", "C-DEUS"],
        "citacao": "É permanente. Quer dizer: Deus jamais deixou de criar.",
    },
    "P-LE-0178-A": {
        "obra": "LE",
        "blocos": ["LE-q0178-2"],
        "questao": 178,
        "voz": "espiritos",
        "assinatura": None,
        "modalidade": "categorica",
        "polaridade": "afirma",
        "conceitos": ["C-PLURALIDADE-MUNDOS", "C-REENCARNACAO", "C-PROGRESSO-ESPIRITUAL"],
        "citacao": (
            "Sim, quando em missão, com o objetivo de auxiliarem o progresso, caso em que "
            "aceitam alegres as tribulações de tal existência, por lhes proporcionar meio de se adiantarem."
        ),
    },
    "P-LE-0233-A": {
        "obra": "LE",
        "blocos": ["LE-q0233-2"],
        "questao": 233,
        "voz": "espiritos",
        "assinatura": None,
        "modalidade": "categorica",
        "polaridade": "afirma",
        "conceitos": ["C-ESCALA-ESPIRITA", "C-PLURALIDADE-MUNDOS", "C-PROGRESSO-ESPIRITUAL"],
        "citacao": (
            "Fazem-no freqüentemente, com o fim de auxiliar-lhes o progresso. A não ser assim, "
            "esses mundos estariam entregues a si mesmos, sem guias para dirigi-los."
        ),
    },
    "P-AG-C06-0015-A": {
        "obra": "AG",
        "blocos": ["AG-c06-i0015-1", "AG-c06-i0016-2"],
        "questao": 15,
        "voz": "espiritos",
        "assinatura": "Galileu",
        "modalidade": "categorica",
        "polaridade": "afirma",
        "conceitos": ["C-CRIACAO", "C-UNIVERSO", "C-PLURALIDADE-MUNDOS"],
        "citacao": (
            "O começo absoluto das coisas remonta, pois, a Deus. As sucessivas aparições delas "
            "no domínio da existência constituem a ordem da criação perpétua. [...] o espaço é "
            "teatro de inimaginável sucessão e simultaneidade de criações. Tais nebulosas, que mal "
            "percebemos nos mais longínquos pontos do céu, são aglomerados de sóis em vias de formação; "
            "tais outras são vias lácteas de mundos habitados"
        ),
    },
    "P-AG-C11-0043-A": {
        "obra": "AG",
        "blocos": ["AG-c11-i0037-1", "AG-c11-i0043-2"],
        "questao": 43,
        "voz": "exposicao_kardec",
        "assinatura": None,
        "modalidade": "categorica",
        "polaridade": "afirma",
        "conceitos": ["C-PLURALIDADE-MUNDOS", "C-PROGRESSO-ESPIRITUAL", "C-REENCARNACAO"],
        "citacao": (
            "Há, pois, emigrações e imigrações coletivas de um mundo para outro, donde resulta a "
            "introdução, na população de um deles, de elementos inteiramente novos. [...] Logo que um "
            "mundo tem chegado a um de seus períodos de transformação, a fim de ascender na hierarquia "
            "dos mundos, operam-se mutações na sua população encarnada e desencarnada."
        ),
    },
    "P-ESE-C03-0019-A": {
        "obra": "ESE",
        "blocos": ["ESE-c03-i0019-2"],
        "questao": 19,
        "voz": "espiritos",
        "assinatura": "Santo Agostinho",
        "modalidade": "categorica",
        "polaridade": "afirma",
        "conceitos": ["C-PLURALIDADE-MUNDOS", "C-PROGRESSO-ESPIRITUAL"],
        "citacao": (
            "Ao mesmo tempo que todos os seres vivos progridem moralmente, progridem materialmente "
            "os mundos em que eles habitam. Quem pudesse acompanhar um mundo em suas diferentes fases, "
            "desde o instante em que se aglomeraram os primeiros átomos destinados a constituí-lo, "
            "vê-lo-ia a percorrer uma escala incessantemente progressiva"
        ),
    },
}

SUPORTES_ESPERADOS = {
    "PR-CRIACAO-LEIS-NATURAIS": ["P-LE-0080-A", "P-AG-C06-0015-A"],
    "PR-PLURALIDADE-MUNDOS": [
        "P-LE-0178-A",
        "P-LE-0233-A",
        "P-AG-C11-0043-A",
        "P-ESE-C03-0019-A",
    ],
}


class TestCosmosConhecimento(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.resultado = v.verificar(v.RAIZ)

    def test_ut001_seis_proposicoes_n1_estritas(self):
        self.assertEqual(self.resultado["erros"], [])
        self.assertEqual(self.resultado["avisos"], [])

        nos = self.resultado["conceitos"]
        blocos = self.resultado["blocos"]

        for pid, esperado in NOVAS_PROPOSICOES.items():
            with self.subTest(proposicao=pid):
                self.assertIn(pid, nos)
                no = nos[pid]
                self.assertEqual(no.get("type"), "Proposicao")
                self.assertEqual(no.get("status"), "aceito")
                self.assertEqual(no.get("scope"), "doutrina")
                self.assertEqual(no.get("voz"), esperado["voz"])
                self.assertEqual(no.get("assinatura"), esperado["assinatura"])
                self.assertEqual(no.get("modalidade"), esperado["modalidade"])
                self.assertEqual(no.get("polaridade"), esperado["polaridade"])
                self.assertEqual(no.get("conceitos"), esperado["conceitos"])
                self.assertEqual(no.get("citacao"), esperado["citacao"])

                fonte = no.get("fonte")
                self.assertIsInstance(fonte, dict)
                self.assertEqual(fonte.get("obra"), esperado["obra"])
                self.assertEqual(fonte.get("nivel"), 1)
                self.assertEqual(fonte.get("questao"), esperado["questao"])
                bids = v.extrair_blocos_proposicao(fonte)
                self.assertEqual(bids, esperado["blocos"])

                texto_blocos = " ".join(blocos[bid]["texto"] for bid in bids)
                self.assertTrue(v.conferir_citacao_literal(no["citacao"], texto_blocos))

    def test_ut002_principios_vinculam_seis_novas_proposicoes(self):
        nos = self.resultado["conceitos"]

        for pr_id, novas_ids in SUPORTES_ESPERADOS.items():
            with self.subTest(principio=pr_id):
                self.assertIn(pr_id, nos)
                pr = nos[pr_id]
                self.assertEqual(pr.get("type"), "Principio")
                self.assertEqual(pr.get("nivel_autoridade"), 1)
                self.assertEqual(pr.get("status"), "aceito")
                suporte = pr.get("suporte") or []
                for pid in novas_ids:
                    self.assertIn(pid, suporte)


if __name__ == "__main__":
    unittest.main()
