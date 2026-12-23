#!/usr/bin/env python3
"""Testes unitários do compilador (compilar.py) e do buscador (buscar.py) do EspiritAI.

Uso:
    python3 -m unittest ferramentas/test_compilar.py -v
"""

from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import buscar as b  # noqa: E402
import compilar as c  # noqa: E402
import test_verificar as tv  # noqa: E402


class TestCompiladorEBuscador(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmpdir = tempfile.TemporaryDirectory()
        cls.saida = Path(cls._tmpdir.name)
        cls.info = c.compilar(c.RAIZ, cls.saida, estrito=True)
        cls.db_path = cls.info["db"]
        cls.grafo_path = cls.info["grafo"]

    @classmethod
    def tearDownClass(cls):
        cls._tmpdir.cleanup()

    def test_integridade_sqlite_e_chaves_estrangeiras(self):
        con = sqlite3.connect(str(self.db_path))
        try:
            self.assertEqual(con.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(con.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(self.info["totais"]["blocos"], 46133)
            self.assertEqual(self.info["totais"]["nos"], 442)
            self.assertEqual(self.info["totais"]["verificacoes"], 20)
            obras = {r[0] for r in con.execute("SELECT codigo FROM obras").fetchall()}
            esperadas = {"LE", "LM", "ESE", "CI", "AG", "OP", "QEE", "ACL", *(f"RE-{ano}" for ano in range(1858, 1870))}
            self.assertEqual(obras, esperadas)
        finally:
            con.close()

    def test_grafo_json_consistente_com_sqlite(self):
        grafo = json.loads(self.grafo_path.read_text(encoding="utf-8"))
        self.assertEqual(len(grafo["nos"]), self.info["totais"]["nos"])
        self.assertGreater(len(grafo["arestas"]), 50)
        ids_nos = {n["id"] for n in grafo["nos"]}
        for a in grafo["arestas"]:
            self.assertIn(a["origem"], ids_nos)
            self.assertIn(a["destino"], ids_nos)

    def test_busca_termo_popular_expande_grafo_de_conceitos(self):
        # "alienígena" não existe no texto de Kardec, mas está em C-PLURALIDADE-MUNDOS.termos_populares
        con = b.abrir_db(self.db_path)
        try:
            res = b.buscar_texto(con, "Eu posso ser um alienígena?")
            ids_nos = {n["id"] for n in res["nos"]}
            ids_exp = {n["id"] for n in res["nos_expandidos_por_conceito"]}
            ids_verif = {v["id"] for v in res["verificacoes"]}
            ids_blocos_exp = {bl["id"] for bl in res["blocos_expandidos_por_conceito"]}

            self.assertIn("C-PLURALIDADE-MUNDOS", ids_nos)
            self.assertIn("PR-PLURALIDADE-MUNDOS", ids_exp | ids_nos)
            self.assertIn("P-LE-0055-A", ids_exp | ids_nos)
            self.assertIn("V03", ids_verif)
            self.assertIn("LE-q0176-2", ids_blocos_exp)
        finally:
            con.close()

    def test_busca_sem_acento_e_por_tese_incompativel(self):
        con = b.abrir_db(self.db_path)
        try:
            res1 = b.buscar_texto(con, "panteismo")
            self.assertIn("C-PANTEISMO", {n["id"] for n in res1["nos"]})
            self.assertIn("PR-DEUS-CAUSA-ATRIBUTOS", {n["id"] for n in res1["nos"]} | {n["id"] for n in res1["nos_expandidos_por_conceito"]})

            res2 = b.buscar_texto(con, "Deus deixara de existir")
            self.assertIn("PR-DEUS-CAUSA-ATRIBUTOS", {n["id"] for n in res2["nos"]})
            # Regressão UX: deve destacar tese incompatível, puxar P-LE-0013-A/LE-q0013-3,
            # não poluir verificações irrelevantes e sempre anexar pergunta_questao aos blocos
            self.assertTrue(
                any(ic["principio_id"] == "PR-DEUS-CAUSA-ATRIBUTOS" for ic in res2["incompativeis_conhecidas"])
            )
            self.assertIn("P-LE-0013-A", {n["id"] for n in res2["nos_expandidos_por_grafo"]})
            self.assertIn("LE-q0013-3", {bl["id"] for bl in res2["blocos_relacionados_grafo"]})
            self.assertEqual(res2["verificacoes"], [])
            for bl in res2["blocos_busca_direta"]:
                if bl["obra"] in ("LE", "QEE") and bl["tipo"] == "resposta":
                    self.assertTrue(bl["pergunta_questao"])
            res2_le = b.buscar_texto(con, "Deus deixara de existir", obra="LE")
            self.assertGreaterEqual(len(res2_le["blocos_busca_direta"]), 1)
            for bl in res2_le["blocos_busca_direta"]:
                self.assertTrue(bl["pergunta_questao"])

            # Regressão subpergunta: LE-q0176-6 deve trazer a subpergunta b) e não a pergunta principal
            res3 = b.buscar_texto(con, "alienígena")
            b176_6 = next(bl for bl in res3["blocos_relacionados_grafo"] if bl["id"] == "LE-q0176-6")
            self.assertIn("indício", b176_6["pergunta_questao"])
        finally:
            con.close()

    def test_analise_de_impacto_cte_recursiva(self):
        con = b.abrir_db(self.db_path)
        try:
            imp = b.analisar_impacto(con, "P-LE-0001-B")
            self.assertIsNotNone(imp)
            impactados = {x["id"] for x in imp["impactados"]}
            self.assertIn("T1", impactados)
            self.assertIn("T4", impactados)
            self.assertIn("PR-DEUS-CAUSA-ATRIBUTOS", impactados)
        finally:
            con.close()

    def test_inspecionar_bloco_e_no(self):
        con = b.abrir_db(self.db_path)
        try:
            bl = b.inspecionar_bloco(con, "LE-q0176-2")
            self.assertIsNotNone(bl)
            self.assertIn("C-PLURALIDADE-MUNDOS", {n["id"] for n in bl["nos_que_citam"]})
            self.assertIn("V03", {v["id"] for v in bl["verificacoes_que_citam"]})

            no = b.inspecionar_no(con, "PR-DEUS-CAUSA-ATRIBUTOS")
            self.assertIsNotNone(no)
            self.assertGreaterEqual(len(no["incompativel_com"]), 5)
        finally:
            con.close()

    def test_compilacao_aborta_se_validacao_falhar(self):
        with tempfile.TemporaryDirectory() as td:
            raiz = Path(td) / "repo"
            saida = Path(td) / "build"
            tv.montar_workspace_valido(raiz)
            # Quebra propositalmente um bloco_id
            p = raiz / "conhecimento/proposicoes/P-LE-0013-A.md"
            p.write_text(p.read_text(encoding="utf-8").replace("LE-q0013-3", "LE-q9999-1"), encoding="utf-8")
            with self.assertRaises(RuntimeError):
                c.compilar(raiz, saida, estrito=True)
            self.assertFalse((saida / "espiritai.db").exists())

    def test_busca_entre_obras_pentateuco(self):
        con = b.abrir_db(self.db_path)
        try:
            res_med = b.buscar_texto(con, "dom gratuito mediunidade vender")
            self.assertIn("ESE-c26-i0007-1", {bl["id"] for bl in res_med["blocos_busca_direta"]})

            res_cuee = b.buscar_texto(con, "controle universal ensino espiritos")
            ids_cuee = {n["id"] for n in res_cuee["nos"]}
            self.assertIn("M-CUEE", ids_cuee)

            res_fe = b.buscar_texto(con, "fé raciocinada")
            ids_fe = {n["id"] for n in res_fe["nos"]}
            blocos_fe = {bl["id"] for bl in res_fe["blocos_busca_direta"]}
            self.assertIn("M-FE-RACIOCINADA", ids_fe)
            self.assertIn("ESE-c19-i0007-3", blocos_fe)

            res_prog = b.buscar_texto(con, "essencialmente progressiva ciência")
            blocos_prog = {bl["id"] for bl in res_prog["blocos_busca_direta"]}
            self.assertIn("AG-c01-i0055-1", blocos_prog)

            res_cobrar = b.buscar_texto(con, "cobrar por consultas mediúnicas")
            self.assertTrue(
                any(ic["principio_id"] == "PR-MEDIUNIDADE-GRATUITA" for ic in res_cobrar["incompativeis_conhecidas"])
            )
            self.assertIn("ESE-c26-i0007-1", {bl["id"] for bl in res_cobrar["blocos_relacionados_grafo"]})
            self.assertIn("LM-i0305-1", {bl["id"] for bl in res_cobrar["blocos_relacionados_grafo"]})
            self.assertIn("V06", {v["id"] for v in res_cobrar["verificacoes"]})

            res_animal = b.buscar_texto(con, "reencarnar em animal")
            self.assertIn("C-METEMPSICOSE", {n["id"] for n in res_animal["nos"]})
            self.assertIn("PR-ESPIRITO-NAO-RETROGRADA", {n["id"] for n in res_animal["nos"]})
            self.assertIn("V01", {v["id"] for v in res_animal["verificacoes"]})

            res_suic = b.buscar_texto(con, "suicídio")
            nos_suic = {n["id"] for n in res_suic["nos"]}
            self.assertIn("PR-SUICIDIO-E-RESPEITO-A-VIDA", nos_suic)
            self.assertIn("P-ESE-C05-0015-A", nos_suic)
            self.assertIn("P-CI-P2C01-0012-A", nos_suic)
        finally:
            con.close()

    def test_busca_onda2_temas_espirituais_e_morais(self):
        con = b.abrir_db(self.db_path)
        try:
            res_obs = b.buscar_texto(con, "obsessão espiritual")
            ids_obs = {n["id"] for n in res_obs["nos"]} | {
                n["id"] for n in res_obs["nos_expandidos_por_conceito"]
            }
            self.assertIn("C-OBSESSAO", ids_obs)
            self.assertIn("PR-OBSESSAO-E-LIVRE-ARBITRIO", ids_obs)
            self.assertIn("P-LE-0474-A", ids_obs)

            res_esq = b.buscar_texto(con, "esquecimento do passado vidas anteriores")
            ids_esq = {n["id"] for n in res_esq["nos"]} | {
                n["id"] for n in res_esq["nos_expandidos_por_conceito"]
            }
            self.assertIn("C-ANAMNESE", ids_esq)
            self.assertIn("PR-ANAMNESE-E-ESQUECIMENTO", ids_esq)

            res_prece = b.buscar_texto(con, "prece")
            ids_prece = {n["id"] for n in res_prece["nos"]} | {
                n["id"] for n in res_prece["nos_expandidos_por_conceito"]
            }
            self.assertIn("C-PRECE", ids_prece)
            self.assertIn("PR-PRECE-E-COMUNICACAO", ids_prece)

            res_aborto = b.buscar_texto(con, "aborto")
            ids_aborto = {n["id"] for n in res_aborto["nos"]} | {
                n["id"] for n in res_aborto["nos_expandidos_por_conceito"]
            }
            self.assertIn("C-ABORTO", ids_aborto)
            self.assertIn("PR-ABORTO-E-RESPONSABILIDADE", ids_aborto)

            res_mil = b.buscar_texto(con, "milagre")
            ids_mil = {n["id"] for n in res_mil["nos"]} | {
                n["id"] for n in res_mil["nos_expandidos_por_conceito"]
            }
            self.assertIn("C-MILAGRE", ids_mil)
            self.assertIn("PR-MILAGRES-E-LEIS-NATURAIS", ids_mil)

            res_escala = b.buscar_texto(con, "escala espírita")
            ids_escala = {n["id"] for n in res_escala["nos"]} | {
                n["id"] for n in res_escala["nos_expandidos_por_conceito"]
            }
            self.assertIn("C-ESCALA-ESPIRITA", ids_escala)
            self.assertIn("PR-ESCALA-ESPIRITA", ids_escala)

            res_prop = b.buscar_texto(con, "propriedade")
            ids_prop = {n["id"] for n in res_prop["nos"]} | {
                n["id"] for n in res_prop["nos_expandidos_por_conceito"]
            }
            self.assertIn("C-PROPRIEDADE", ids_prop)
            self.assertIn("PR-PROPRIEDADE-E-JUSTICA-SOCIAL", ids_prop)
        finally:
            con.close()

    def test_busca_onda3_temas_doutrinarios_e_sociais(self):
        con = b.abrir_db(self.db_path)
        try:
            casos = [
                ("demônio satanás", {"C-DEMONIO", "PR-ANJOS-E-DEMONIOS", "P-LE-0131-A"}),
                ("anjo da guarda", {"C-ANJO-GUARDA", "PR-ESPIRITOS-PROTETORES", "P-LE-0490-A"}),
                ("pena de morte", {"C-PENA-DE-MORTE", "PR-PENA-DE-MORTE", "P-LE-0760-A"}),
                ("divórcio casamento", {"C-DIVORCIO", "PR-CASAMENTO-E-IGUALDADE", "P-ESE-C22-0005-A"}),
                ("legítima defesa guerra", {"C-GUERRA", "PR-GUERRA-E-LEGITIMA-DEFESA", "P-LE-0748-A"}),
                ("sonhos emancipação", {"C-SONO-SONHOS", "PR-EMANCIPACAO-DA-ALMA"}),
                ("fatalidade destino", {"C-FATALIDADE", "PR-FATALIDADE-E-ESCOLHA"}),
                ("talismã feitiço superstição", {"C-SUPERSTICAO", "PR-SEM-SUPERSTICOES"}),
                ("adivinhação futuro", {"C-ADIVINHACAO", "PR-INCOGNOSCIBILIDADE-DO-FUTURO"}),
                ("trabalho repouso", {"C-TRABALHO", "PR-LEI-DO-TRABALHO"}),
            ]
            for consulta, esperados in casos:
                res = b.buscar_texto(con, consulta)
                encontrados = {n["id"] for n in res["nos"]} | {
                    n["id"] for n in res["nos_expandidos_por_conceito"]
                }
                for eid in esperados:
                    self.assertIn(eid, encontrados, f"Esperava {eid} ao buscar {consulta!r}")
        finally:
            con.close()

    def test_busca_obras_apoio_op_qee_re(self):
        con = b.abrir_db(self.db_path)
        try:
            for obra in ("OP", "QEE", "RE-1858", "RE-1869"):
                res = b.buscar_texto(con, "espírito", obra=obra, limite_blocos=5)
                blocos = res["blocos_busca_direta"]
                self.assertGreater(len(blocos), 0, f"Esperava resultados em {obra}")
                self.assertTrue(all(bl["obra"] == obra for bl in blocos))

            bl_qee = b.inspecionar_bloco(con, "QEE-c01-i0001-2")
            self.assertIsNotNone(bl_qee)
            self.assertEqual(bl_qee["bloco"]["tipo"], "resposta")
            self.assertTrue(b.pergunta_do_bloco(con, bl_qee["bloco"]["unidade_id"], bl_qee["bloco"]["ordem"]))

            bl_re = b.inspecionar_bloco(con, "RE1858-m01-001-1")
            self.assertIsNotNone(bl_re)
            self.assertEqual(bl_re["unidade"]["obra"], "RE-1858")
        finally:
            con.close()

    def test_busca_onda4_lacunas_pentateuco(self):
        con = b.abrir_db(self.db_path)
        try:
            casos = [
                ("perdão vingança", {"PR-PERDAO-E-RECONCILIACAO", "C-PERDAO"}),
                ("indulgência maledicência", {"PR-INDULGENCIA-E-MALEDICENCIA", "C-INDULGENCIA"}),
                ("orgulho humildade", {"PR-ORGULHO-E-HUMILDADE", "C-ORGULHO"}),
                ("egoísmo caridade", {"PR-COMBATE-AO-EGOISMO", "C-EGOISMO"}),
                ("animais princípio inteligente", {"C-ANIMAIS-PRINCIPIO-INTELIGENTE"}),
            ]
            for consulta, esperados in casos:
                res = b.buscar_texto(con, consulta)
                encontrados = {n["id"] for n in res["nos"]} | {
                    n["id"] for n in res["nos_expandidos_por_conceito"]
                }
                for eid in esperados:
                    self.assertIn(eid, encontrados, f"Esperava {eid} ao buscar {consulta!r}")
        finally:
            con.close()


if __name__ == "__main__":
    unittest.main()
