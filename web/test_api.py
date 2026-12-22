#!/usr/bin/env python3
"""Testes de integração da API REST e do servidor HTTP do Crivarium MVP (Fase 5).

Uso:
    python3 -m unittest web/test_api.py -v
"""

from __future__ import annotations

import json
import sys
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from web import servidor as srv_mod  # noqa: E402


class TestCrivariumAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = srv_mod.criar_servidor("127.0.0.1", 0, srv_mod.DB_PADRAO, silencioso=True)
        cls.port = cls.server.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def _get(self, path: str) -> tuple[int, str, str]:
        req = urllib.request.Request(f"{self.base}{path}", method="GET")
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, resp.headers.get("Content-Type", ""), resp.read().decode("utf-8")
        except urllib.error.HTTPError as err:
            try:
                return err.code, err.headers.get("Content-Type", ""), err.read().decode("utf-8")
            finally:
                err.close()

    def _get_json(self, path: str) -> tuple[int, dict]:
        status, _, body = self._get(path)
        return status, json.loads(body)

    def _post_json(self, path: str, payload: dict) -> tuple[int, dict]:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base}{path}",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            try:
                return err.code, json.loads(err.read().decode("utf-8"))
            finally:
                err.close()

    def test_estaticos_e_seguranca_path_traversal(self):
        st, ctype, html = self._get("/")
        self.assertEqual(st, 200)
        self.assertIn("text/html", ctype)
        self.assertIn("Crivarium", html)

        st_css, ctype_css, _ = self._get("/styles.css")
        self.assertEqual(st_css, 200)
        self.assertIn("text/css", ctype_css)

        st_js, ctype_js, _ = self._get("/app.js")
        self.assertEqual(st_js, 200)
        self.assertIn("javascript", ctype_js)

        st_trav, _ = self._get_json("/../README.md")
        self.assertIn(st_trav, (403, 404))

    def test_saude_e_obras(self):
        st, data = self._get_json("/api/saude")
        self.assertEqual(st, 200)
        self.assertEqual(data["status"], "ok")
        self.assertEqual(int(data["meta"]["total_blocos"]), 11675)
        self.assertEqual(int(data["meta"]["total_nos"]), 261)
        self.assertEqual(int(data["meta"]["total_verificacoes"]), 8)

        st_o, obras_data = self._get_json("/api/obras")
        self.assertEqual(st_o, 200)
        codigos = [o["codigo"] for o in obras_data["obras"]]
        self.assertEqual(codigos, ["LE", "LM", "ESE", "CI", "AG"])

    def test_buscar_ux_segura_e_filtros(self):
        q = urllib.parse.quote("Deus deixará de existir")
        st, data = self._get_json(f"/api/buscar?q={q}")
        self.assertEqual(st, 200)
        self.assertTrue(any(ic["principio_id"] == "PR-DEUS-CAUSA-ATRIBUTOS" for ic in data["incompativeis_conhecidas"]))
        self.assertTrue(any(ic.get("bloco_suporte") for ic in data["incompativeis_conhecidas"]))
        for bl in data["blocos_busca_direta"]:
            if bl["tipo"] != "pergunta":
                self.assertTrue(bl.get("pergunta_questao"))

        # Filtro de camada
        st_f, df = self._get_json("/api/buscar?q=obsessao&camada=principios")
        self.assertEqual(st_f, 200)
        self.assertTrue(all(n["tipo"] == "Principio" for n in df["nos"]))

        # Filtro de obra
        st_ob, dob = self._get_json("/api/buscar?q=prece&obra=ESE")
        self.assertEqual(st_ob, 200)
        self.assertTrue(all(bl["obra"] == "ESE" for bl in dob["blocos_busca_direta"]))

    def test_inspecionar_no_bloco_e_impacto(self):
        st_n, no = self._get_json("/api/nos/PR-DEUS-CAUSA-ATRIBUTOS")
        self.assertEqual(st_n, 200)
        self.assertEqual(no["id"], "PR-DEUS-CAUSA-ATRIBUTOS")
        self.assertGreaterEqual(len(no["incompativel_com"]), 1)

        st_i, imp = self._get_json("/api/nos/P-LE-0001-B/impacto")
        self.assertEqual(st_i, 200)
        ids_imp = {x["id"] for x in imp["impactados"]}
        self.assertIn("PR-DEUS-CAUSA-ATRIBUTOS", ids_imp)
        self.assertIn("T1", ids_imp)

        st_b, bl = self._get_json("/api/blocos/LE-q0176-2")
        self.assertEqual(st_b, 200)
        self.assertEqual(bl["bloco"]["id"], "LE-q0176-2")
        self.assertIn("Guillon", bl["unidade"].get("traducao") or "")
        self.assertGreaterEqual(len(bl["contexto"]), 2)

        st_404, _ = self._get_json("/api/nos/NAO-EXISTE-XYZ")
        self.assertEqual(st_404, 404)

    def test_grafo_foco_e_visao_geral(self):
        st, gf = self._get_json("/api/grafo?foco=PR-DEUS-CAUSA-ATRIBUTOS&profundidade=1")
        self.assertEqual(st, 200)
        self.assertEqual(gf["foco"], "PR-DEUS-CAUSA-ATRIBUTOS")
        ids = {n["id"] for n in gf["nos"]}
        self.assertIn("PR-DEUS-CAUSA-ATRIBUTOS", ids)
        self.assertGreater(len(gf["arestas"]), 0)

        st_all, ga = self._get_json("/api/grafo?tipos=Meta,Principio,Teorema")
        self.assertEqual(st_all, 200)
        self.assertTrue(all(n["tipo"] in {"Meta", "Principio", "Teorema"} for n in ga["nos"]))

    def test_verificacoes_e_crivo_auditado_vs_triagem(self):
        st_v, vl = self._get_json("/api/verificacoes")
        self.assertEqual(st_v, 200)
        self.assertEqual(len(vl["verificacoes"]), 8)

        # Caso auditado V03
        st_c3, c3 = self._post_json(
            "/api/crivo",
            {"texto": "Eu posso ser um alienígena? (i.e. um espírito que fez parte de sua evolução em outros mundos e agora continua sua jornada neste planeta)"},
        )
        self.assertEqual(st_c3, 200)
        self.assertEqual(c3["modo_analise"], "verificacao_auditada")
        self.assertEqual(c3["verificacao_id"], "V03")
        self.assertEqual(c3["veredito_geral"], "COMPATIVEL")
        self.assertEqual(c3["bloco_destaque"], "LE-q0176-2")

        # Caso auditado V06
        st_c6, c6 = self._post_json("/api/crivo", {"texto": "Um médium pode cobrar dinheiro pelas consultas mediúnicas"})
        self.assertEqual(st_c6, 200)
        self.assertEqual(c6["verificacao_id"], "V06")
        self.assertEqual(c6["veredito_geral"], "INCOMPATIVEL_DIRETO")

        # Triagem livre (não deve mascarar como verificacao_auditada)
        st_t, tr = self._post_json("/api/crivo", {"texto": "Como funciona a obsessão espiritual e a fascinação?"})
        self.assertEqual(st_t, 200)
        self.assertEqual(tr["modo_analise"], "triagem_local")
        self.assertTrue(tr["afirmacoes_atomicas"])

        # Tema inexistente -> NAO_ABORDADO honesto
        st_n, na = self._post_json("/api/crivo", {"texto": "xkzqwerty zzzqplm"})
        self.assertEqual(st_n, 200)
        self.assertEqual(na["modo_analise"], "triagem_local")
        self.assertEqual(na["veredito_geral"], "NAO_ABORDADO")
        self.assertFalse(na["cobertura_completa"])

        # Entrada vazia -> 400
        st_400, _ = self._post_json("/api/crivo", {"texto": "   "})
        self.assertEqual(st_400, 400)


if __name__ == "__main__":
    unittest.main()
