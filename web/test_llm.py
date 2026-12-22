#!/usr/bin/env python3
"""Testes unitários do motor LLM opcional e da trava M-ANTI-ALUCINACAO (Fase 5b).

Uso:
    python3 -m unittest web/test_llm.py -v
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from ferramentas import buscar as b  # noqa: E402
from web import crivo as c  # noqa: E402
from web import llm as llm_mod  # noqa: E402


class TestLLMGuardrails(unittest.TestCase):
    def test_detectar_config_e_status_nao_expoe_chave(self):
        st_off = llm_mod.obter_status_llm({})
        self.assertFalse(st_off["disponivel"])
        self.assertEqual(st_off["modo_padrao"], "local")

        st_on = llm_mod.obter_status_llm({"OPENAI_API_KEY": "sk-super-secret-value", "CRIVARIUM_LLM_MODEL": "gpt-4o-mini"})
        self.assertTrue(st_on["disponivel"])
        self.assertEqual(st_on["provedor"], "openai_compat")
        self.assertEqual(st_on["modelo"], "gpt-4o-mini")
        self.assertNotIn("sk-super-secret-value", json.dumps(st_on))

        st_ollama = llm_mod.obter_status_llm({"CRIVARIUM_LLM_BASE_URL": "http://localhost:11434/v1"})
        self.assertTrue(st_ollama["disponivel"])
        self.assertEqual(st_ollama["provedor"], "openai_compat")

        st_gem = llm_mod.obter_status_llm({"GEMINI_API_KEY": "AIza-fake"})
        self.assertTrue(st_gem["disponivel"])
        self.assertEqual(st_gem["provedor"], "gemini")

    def test_carregar_env_arquivo_nao_sobrescreve(self):
        with tempfile.TemporaryDirectory() as td:
            envp = Path(td) / ".env"
            envp.write_text("# comentario\nCRIVARIUM_TEST_A=novo\nCRIVARIUM_TEST_B='aspas'\n", encoding="utf-8")
            with mock.patch.dict("os.environ", {"CRIVARIUM_TEST_A": "existente"}, clear=False):
                llm_mod.carregar_env_arquivo(envp)
                self.assertEqual(llm_mod.os.environ["CRIVARIUM_TEST_A"], "existente")
                self.assertEqual(llm_mod.os.environ["CRIVARIUM_TEST_B"], "aspas")

    def test_trava_anti_alucinacao_remove_ids_falsos_e_rebaixa_veredito(self):
        con = b.abrir_db()
        try:
            # Caso 1: mistura de ID real e falso -> mantém real, remove falso e registra alerta
            bruto1 = {
                "titulo": "Teste misto",
                "veredito_geral": "INCOMPATIVEL_DIRETO",
                "confianca": "alta",
                "cobertura_completa": True,
                "afirmacoes_atomicas": [
                    {
                        "id": "A1",
                        "enunciado": "Deus teve começo.",
                        "veredito": "INCOMPATIVEL_DIRETO",
                        "confianca": "alta",
                        "explicacao": "Contradiz a eternidade divina.",
                        "blocos_citados": ["LE-q0013-3", "LE-q9999-9"],
                        "nos_citados": ["PR-DEUS-CAUSA-ATRIBUTOS", "PR-INEXISTENTE"],
                    }
                ],
            }
            v1 = llm_mod.validar_resposta_llm(con, bruto1)
            self.assertEqual(v1["veredito_geral"], "INCOMPATIVEL_DIRETO")
            self.assertEqual(v1["afirmacoes_atomicas"][0]["blocos_citados"], ["LE-q0013-3"])
            self.assertEqual(v1["afirmacoes_atomicas"][0]["nos_citados"], ["PR-DEUS-CAUSA-ATRIBUTOS"])
            self.assertTrue(any("LE-q9999-9" in a for a in v1["alertas_auditoria"]))
            self.assertTrue(any("PR-INEXISTENTE" in a for a in v1["alertas_auditoria"]))

            # Caso 2: veredito categórico apenas com bloco inventado -> rebaixado para NAO_ABORDADO
            bruto2 = {
                "titulo": "Teste sem lastro",
                "veredito_geral": "COMPATIVEL",
                "confianca": "alta",
                "cobertura_completa": True,
                "afirmacoes_atomicas": [
                    {
                        "id": "A1",
                        "enunciado": "Afirmação inventada",
                        "veredito": "COMPATIVEL",
                        "confianca": "alta",
                        "explicacao": "Sem fonte válida.",
                        "blocos_citados": ["LE-q8888-1"],
                        "nos_citados": [],
                    }
                ],
            }
            v2 = llm_mod.validar_resposta_llm(con, bruto2)
            self.assertEqual(v2["veredito_geral"], "NAO_ABORDADO")
            self.assertEqual(v2["confianca"], "baixa")
            self.assertFalse(v2["cobertura_completa"])
            self.assertEqual(v2["afirmacoes_atomicas"][0]["veredito"], "NAO_ABORDADO")
        finally:
            con.close()

    def test_crivo_usa_llm_quando_disponivel_e_faz_fallback_em_erro(self):
        con = b.abrir_db()
        try:
            cfg = llm_mod.ConfigLLM(
                provedor="openai_compat",
                modelo="modelo-teste",
                base_url="http://localhost:11434/v1",
                api_key="",
            )
            fake_json = json.dumps({
                "titulo": "Análise via mock LLM",
                "formulacao_caridosa": "Pergunta sobre obsessão.",
                "veredito_geral": "TENSAO",
                "confianca": "media",
                "cobertura_completa": False,
                "ressalva_geral": "Requer exame moral.",
                "afirmacoes_atomicas": [
                    {
                        "id": "A1",
                        "enunciado": "A obsessão envolve influência espiritual.",
                        "veredito": "COMPATIVEL",
                        "confianca": "alta",
                        "explicacao": "Há respaldo em LM.",
                        "blocos_citados": ["LM-i0237-1"],
                        "nos_citados": ["C-OBSESSAO"],
                    }
                ],
            })
            with mock.patch.object(llm_mod, "detectar_config_llm", return_value=cfg), mock.patch.object(
                llm_mod, "chamar_llm", return_value=fake_json
            ):
                res = c.passar_pelo_crivo(con, "Como a obsessão atua no pensamento?", modo="auto")
                self.assertEqual(res["modo_analise"], "llm_aterrado")
                self.assertEqual(res["bloco_destaque"], "LM-i0237-1")
                self.assertEqual(res["afirmacoes_atomicas"][0]["veredito"], "COMPATIVEL")

            with mock.patch.object(llm_mod, "detectar_config_llm", return_value=cfg), mock.patch.object(
                llm_mod, "chamar_llm", side_effect=RuntimeError("rede indisponível")
            ):
                res_fb = c.passar_pelo_crivo(con, "Como a obsessão atua no pensamento?", modo="auto")
                self.assertEqual(res_fb["modo_analise"], "triagem_local")
                self.assertTrue(any("rede indisponível" in a for a in res_fb["alertas_auditoria"]))
        finally:
            con.close()


if __name__ == "__main__":
    unittest.main()
