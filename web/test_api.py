#!/usr/bin/env python3
"""Testes de integração da API REST e do servidor HTTP do EspiritAI MVP (Fase 5).

Uso:
    python3 -m unittest web/test_api.py -v
"""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from ferramentas import compilar as comp_mod  # noqa: E402
from web import llm as llm_mod  # noqa: E402
from web import servidor as srv_mod  # noqa: E402


class TestEspiritAIAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmpdir = tempfile.TemporaryDirectory()
        info = comp_mod.compilar(comp_mod.RAIZ, Path(cls._tmpdir.name), estrito=True)
        cls.db_path = info["db"]
        cls.server = srv_mod.criar_servidor("127.0.0.1", 0, cls.db_path, silencioso=True)
        cls.port = cls.server.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        cls._tmpdir.cleanup()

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
        self.assertIn("EspiritAI", html)
        self.assertIn("Para crer, não basta ver", html)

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
        versao_esperada = (RAIZ / "version.txt").read_text(encoding="utf-8").strip()
        self.assertEqual(data["app"]["versao"], versao_esperada)
        self.assertEqual(data["app"]["repositorio"], "https://github.com/joaovic/espiritai")
        self.assertEqual(int(data["meta"]["total_blocos"]), 46133)
        self.assertEqual(int(data["meta"]["total_nos"]), 442)
        self.assertEqual(int(data["meta"]["total_verificacoes"]), 20)

        st_o, obras_data = self._get_json("/api/obras")
        self.assertEqual(st_o, 200)
        codigos = [o["codigo"] for o in obras_data["obras"]]
        esperadas = ["LE", "LM", "ESE", "CI", "AG", "OP", "QEE", *(f"RE-{ano}" for ano in range(1858, 1870)), "ACL"]
        self.assertEqual(codigos, esperadas)

        st_n, nos_data = self._get_json("/api/nos?limite=500")
        self.assertEqual(st_n, 200)
        self.assertEqual(nos_data["total"], 419)
        self.assertEqual(len(nos_data["nos"]), 419)

        st_n_all, nos_all = self._get_json("/api/nos?limite=500&incluir_revogados=true")
        self.assertEqual(st_n_all, 200)
        self.assertEqual(nos_all["total"], 442)
        self.assertEqual(len(nos_all["nos"]), 442)

    def test_buscar_ux_segura_e_filtros(self):
        q = urllib.parse.quote("Deus deixará de existir")
        st, data = self._get_json(f"/api/buscar?q={q}")
        self.assertEqual(st, 200)
        self.assertTrue(any(ic["principio_id"] == "PR-DEUS-CAUSA-ATRIBUTOS" for ic in data["incompativeis_conhecidas"]))
        self.assertTrue(any(ic.get("bloco_suporte") for ic in data["incompativeis_conhecidas"]))
        for bl in data["blocos_busca_direta"]:
            if bl["obra"] in ("LE", "QEE") and bl["tipo"] == "resposta":
                self.assertTrue(bl.get("pergunta_questao"))

        # Filtro de camada
        st_f, df = self._get_json("/api/buscar?q=obsessao&camada=principios")
        self.assertEqual(st_f, 200)
        self.assertTrue(all(n["tipo"] == "Principio" for n in df["nos"]))

        # Filtro por obras do Pentateuco, apoio e Revista Espírita
        for obra_cod in ("ESE", "OP", "QEE", "RE-1858"):
            st_ob, dob = self._get_json(f"/api/buscar?q=espirito&obra={obra_cod}")
            self.assertEqual(st_ob, 200)
            self.assertGreater(len(dob["blocos_busca_direta"]), 0, f"Sem hits em {obra_cod}")
            self.assertTrue(all(bl["obra"] == obra_cod for bl in dob["blocos_busca_direta"]))

        # Filtro por ACL (Nível 2 — obra complementar)
        st_acl, dacl = self._get_json("/api/buscar?q=capela&obra=ACL")
        self.assertEqual(st_acl, 200)
        self.assertGreater(len(dacl["blocos_busca_direta"]), 0)
        self.assertTrue(all(bl["obra"] == "ACL" and bl["nivel"] == 2 for bl in dacl["blocos_busca_direta"]))

        # Filtro agrupado RE (todas as Revistas Espíritas 1858-1869)
        st_re, dre = self._get_json("/api/buscar?q=espirito&obra=RE")
        self.assertEqual(st_re, 200)
        self.assertGreater(len(dre["blocos_busca_direta"]), 0)
        self.assertTrue(all(bl["obra"].startswith("RE-") for bl in dre["blocos_busca_direta"]))
        self.assertEqual(dre["blocos_relacionados_grafo"], [])

        # Inspeção de bloco da Revista Espírita
        st_bre, bre = self._get_json("/api/blocos/RE1858-m01-001-1")
        self.assertEqual(st_bre, 200)
        self.assertEqual(bre["unidade"]["obra"], "RE-1858")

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
        self.assertEqual(len(vl["verificacoes"]), 20)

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
        self.assertEqual(len(tr["base_consultada"]), 20)

        # Tema inexistente -> NAO_ABORDADO honesto
        st_n, na = self._post_json("/api/crivo", {"texto": "xkzqwerty zzzqplm"})
        self.assertEqual(st_n, 200)
        self.assertEqual(na["modo_analise"], "triagem_local")
        self.assertEqual(na["veredito_geral"], "NAO_ABORDADO")
        self.assertFalse(na["cobertura_completa"])

        # Entrada vazia -> 400
        st_400, _ = self._post_json("/api/crivo", {"texto": "   "})
        self.assertEqual(st_400, 400)

    def test_triagem_casos_representativos_v09_a_v20(self):
        casos = [
            (
                "A obsessão é uma possessão demoníaca definitiva que acontece contra a vontade da vítima e só se cura com rituais de exorcismo.",
                "V09",
                "INCOMPATIVEL_DIRETO",
            ),
            (
                "O aborto provocado é uma decisão moralmente neutra, sem consequências para o Espírito em formação.",
                "V10",
                "INCOMPATIVEL_DIRETO",
            ),
            (
                "A eutanásia é lícita: diante de sofrimento incurável, o homem tem o direito de abreviar a própria vida ou a de um moribundo para poupar dor.",
                "V11",
                "INCOMPATIVEL_DIRETO",
            ),
            (
                "A pena de morte é uma exigência eterna da justiça divina que os tribunais humanos devem aplicar em nome de Deus.",
                "V13",
                "INCOMPATIVEL_DIRETO",
            ),
            (
                "A indissolubilidade absoluta do casamento civil vem da Lei de Deus, de modo que o divórcio é sempre contrário à lei divina.",
                "V14",
                "INCOMPATIVEL_DIRETO",
            ),
            (
                "Amuletos, talismãs, palavras mágicas e a posição dos astros têm poder sobrenatural sobre os Espíritos e sobre o destino.",
                "V16",
                "INCOMPATIVEL_DIRETO",
            ),
            (
                "A prece é útil e eficaz para ajudar a nós mesmos, aos vivos e aos mortos.",
                "V18",
                "COMPATIVEL_COM_RESSALVAS",
            ),
            (
                "O passe e a imposição das mãos atuam por leis naturais dos fluidos e do magnetismo, potencializados pelos bons Espíritos e pela elevação moral.",
                "V19",
                "COMPATIVEL",
            ),
        ]
        for texto, vid_esp, veredito_esp in casos:
            st, res = self._post_json("/api/crivo", {"texto": texto, "modo": "local"})
            self.assertEqual(st, 200)
            self.assertEqual(res["modo_analise"], "verificacao_auditada")
            self.assertEqual(res["verificacao_id"], vid_esp)
            self.assertEqual(res["veredito_geral"], veredito_esp)
            self.assertTrue(res["bloco_destaque"])

    def test_endpoints_byok_provedores_modelos_teste_e_crivo(self):
        # 1) HTML inclui view de configurações e banner dispensável
        st_html, _, html = self._get("/")
        self.assertEqual(st_html, 200)
        self.assertIn('id="view-config"', html)
        self.assertIn('id="llm-setup-banner"', html)

        # 2) Catálogo público de provedores
        st_p, prov_data = self._get_json("/api/llm/provedores")
        self.assertEqual(st_p, 200)
        ids = {p["id"] for p in prov_data["provedores"]}
        self.assertIn("gemini", ids)
        self.assertIn("openai", ids)
        self.assertIn("anthropic", ids)
        self.assertIn("custom", ids)
        self.assertIn("permite_url_local", prov_data)

        # 3) /api/crivo aceita llm_config do usuário e retorna origem_llm = "usuario"
        fake_resp = json.dumps({
            "titulo": "Teste BYOK",
            "veredito_geral": "COMPATIVEL",
            "confianca": "media",
            "cobertura_completa": False,
            "afirmacoes_atomicas": [
                {
                    "id": "A1",
                    "enunciado": "A obsessão envolve influência espiritual.",
                    "veredito": "COMPATIVEL",
                    "confianca": "alta",
                    "explicacao": "Respaldo em LM.",
                    "blocos_citados": ["LM-i0237-1"],
                    "nos_citados": ["C-OBSESSAO"],
                }
            ],
        })
        user_key = "AQ.UserApiKeyNeverExpose123"
        with mock.patch.object(llm_mod, "chamar_llm", return_value=fake_resp) as m_call:
            st_c, res_c = self._post_json(
                "/api/crivo",
                {
                    "texto": "Como a obsessão influencia o pensamento?",
                    "modo": "llm",
                    "llm_config": {
                        "provider": "gemini",
                        "api_key": user_key,
                        "model": "gemini-3.5-flash-lite",
                    },
                },
            )
        self.assertEqual(st_c, 200)
        self.assertEqual(res_c["modo_analise"], "llm_aterrado")
        self.assertEqual(res_c["origem_llm"], "usuario")
        self.assertIn("sua chave", res_c["rotulo_modo"])
        self.assertNotIn(user_key, json.dumps(res_c))
        self.assertEqual(m_call.call_args[0][0].api_key, user_key)

        # 4) llm_config inválido retorna 400 sem acionar .env
        with mock.patch.object(llm_mod, "chamar_llm") as m_call_bad:
            st_bad, err_bad = self._post_json(
                "/api/crivo",
                {
                    "texto": "Como funciona a obsessão?",
                    "modo": "auto",
                    "llm_config": {"provider": "openai", "api_key": "", "model": "gpt-4o-mini"},
                },
            )
        self.assertEqual(st_bad, 400)
        self.assertIn("erro", err_bad)
        m_call_bad.assert_not_called()

        # 5) /api/llm/modelos e /api/llm/testar
        with mock.patch.object(
            llm_mod,
            "listar_modelos_provedor",
            return_value={"provedor_id": "gemini", "provedor": "gemini", "modelos": [{"id": "gemini-3.5-flash-lite", "label": "gemini-3.5-flash-lite"}], "total": 1},
        ):
            st_m, res_m = self._post_json("/api/llm/modelos", {"provider": "gemini", "api_key": user_key})
        self.assertEqual(st_m, 200)
        self.assertEqual(res_m["total"], 1)

        with mock.patch.object(
            llm_mod,
            "testar_conexao_llm",
            return_value={"ok": True, "provedor_id": "gemini", "provedor": "gemini", "modelo": "gemini-3.5-flash-lite", "mensagem": "OK"},
        ):
            st_t, res_t = self._post_json(
                "/api/llm/testar",
                {"provider": "gemini", "api_key": user_key, "model": "gemini-3.5-flash-lite"},
            )
        self.assertEqual(st_t, 200)
        self.assertTrue(res_t["ok"])


if __name__ == "__main__":
    unittest.main()
