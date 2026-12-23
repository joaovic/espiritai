#!/usr/bin/env python3
"""Testes unitários do motor LLM opcional e da trava M-ANTI-ALUCINACAO (Fase 5b).

Uso:
    python3 -m unittest web/test_llm.py -v
"""

from __future__ import annotations

import io
import json
import sqlite3
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from ferramentas import buscar as b  # noqa: E402
from ferramentas import compilar as comp_mod  # noqa: E402
from web import crivo as c  # noqa: E402
from web import llm as llm_mod  # noqa: E402


class TestLLMGuardrails(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmpdir = tempfile.TemporaryDirectory()
        info = comp_mod.compilar(comp_mod.RAIZ, Path(cls._tmpdir.name), estrito=True)
        cls.db_path = info["db"]

    @classmethod
    def tearDownClass(cls):
        cls._tmpdir.cleanup()
    def test_detectar_config_e_status_nao_expoe_chave(self):
        st_off = llm_mod.obter_status_llm({})
        self.assertFalse(st_off["disponivel"])
        self.assertEqual(st_off["modo_padrao"], "local")

        st_on = llm_mod.obter_status_llm({"OPENAI_API_KEY": "sk-super-secret-value", "ESPIRITAI_LLM_MODEL": "gpt-4o-mini"})
        self.assertTrue(st_on["disponivel"])
        self.assertEqual(st_on["provedor"], "openai_compat")
        self.assertEqual(st_on["modelo"], "gpt-4o-mini")
        self.assertNotIn("sk-super-secret-value", json.dumps(st_on))

        st_ollama = llm_mod.obter_status_llm({"ESPIRITAI_LLM_BASE_URL": "http://localhost:11434/v1"})
        self.assertTrue(st_ollama["disponivel"])
        self.assertEqual(st_ollama["provedor"], "openai_compat")

        st_legado = llm_mod.obter_status_llm({"OPENAI_API_KEY": "sk-legacy", "CRIVARIUM_LLM_MODEL": "gpt-4o-mini"})
        self.assertTrue(st_legado["disponivel"])
        self.assertEqual(st_legado["modelo"], "gpt-4o-mini")

        st_gem = llm_mod.obter_status_llm({"GEMINI_API_KEY": "AIza-fake"})
        self.assertTrue(st_gem["disponivel"])
        self.assertEqual(st_gem["provedor"], "gemini")

    def test_carregar_env_arquivo_nao_sobrescreve(self):
        with tempfile.TemporaryDirectory() as td:
            envp = Path(td) / ".env"
            envp.write_text("# comentario\nESPIRITAI_TEST_A=novo\nESPIRITAI_TEST_B='aspas'\n", encoding="utf-8")
            with mock.patch.dict("os.environ", {"ESPIRITAI_TEST_A": "existente"}, clear=False):
                llm_mod.carregar_env_arquivo(envp)
                self.assertEqual(llm_mod.os.environ["ESPIRITAI_TEST_A"], "existente")
                self.assertEqual(llm_mod.os.environ["ESPIRITAI_TEST_B"], "aspas")

    def test_trava_anti_alucinacao_remove_ids_falsos_e_rebaixa_veredito(self):
        con = b.abrir_db(self.db_path)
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
        con = b.abrir_db(self.db_path)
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

    def test_diagnostico_http_401_403_404_429_sem_vazar_chave(self):
        con = b.abrir_db(self.db_path)
        try:
            def fazer_http_error(code: int, url: str, body_dict: dict) -> urllib.error.HTTPError:
                raw = json.dumps(body_dict).encode("utf-8")
                return urllib.error.HTTPError(
                    url=url,
                    code=code,
                    msg=f"HTTP {code}",
                    hdrs={},
                    fp=io.BytesIO(raw),
                )

            # 1) Gemini 401 com ACCESS_TOKEN_TYPE_UNSUPPORTED e token não-AIza
            fake_aq = "AQ.Ab8FAKE_TOKEN_NAO_VAZAR_999"
            cfg_gem = llm_mod.ConfigLLM(
                provedor="gemini",
                modelo="gemini-4-hydrogen",
                base_url="https://generativelanguage.googleapis.com",
                api_key=fake_aq,
            )
            err_401_gem = fazer_http_error(
                401,
                "https://generativelanguage.googleapis.com/v1beta/models/gemini-4-hydrogen:generateContent",
                {
                    "error": {
                        "code": 401,
                        "message": f"API keys are not supported by this API. key={fake_aq}",
                        "status": "UNAUTHENTICATED",
                        "details": [{"reason": "ACCESS_TOKEN_TYPE_UNSUPPORTED"}],
                    }
                },
            )
            with mock.patch("urllib.request.urlopen", side_effect=err_401_gem):
                with self.assertRaises(llm_mod.ErroLLM) as ctx:
                    llm_mod.chamar_llm(cfg_gem, "sys", "usr")
                msg = str(ctx.exception)
                self.assertIn("401", msg)
                self.assertIn("ACCESS_TOKEN_TYPE_UNSUPPORTED", msg)
                self.assertIn("AQ.", msg)
                self.assertIn("generativelanguage.googleapis.com", msg)
                self.assertIn("gemini-3.5-flash-lite", msg)
                self.assertNotIn(fake_aq, msg)
                self.assertNotIn("AQ.Ab8", msg)

            # 1b) Gemini 401 genérico (sem ACCESS_TOKEN_TYPE_UNSUPPORTED no corpo) não emite erro falso
            err_401_gen = fazer_http_error(
                401,
                "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent",
                {
                    "error": {
                        "code": 401,
                        "message": f"API key not valid. key={fake_aq}",
                        "status": "UNAUTHENTICATED",
                        "details": [{"reason": "API_KEY_INVALID"}],
                    }
                },
            )
            with mock.patch("urllib.request.urlopen", side_effect=err_401_gen):
                with self.assertRaises(llm_mod.ErroLLM) as ctx_gen:
                    llm_mod.chamar_llm(cfg_gem, "sys", "usr")
                msg_gen = str(ctx_gen.exception)
                self.assertIn("401", msg_gen)
                self.assertNotIn("ACCESS_TOKEN_TYPE_UNSUPPORTED", msg_gen)
                self.assertIn("API_KEY_INVALID", msg_gen)
                self.assertIn("generativelanguage.googleapis.com", msg_gen)
                self.assertNotIn(fake_aq, msg_gen)

            # 2) Fallback completo no Crivo sem vazar a chave fake
            err_401_crivo = fazer_http_error(
                401,
                "https://generativelanguage.googleapis.com/v1beta/models/gemini-4-hydrogen:generateContent",
                {"error": {"status": "UNAUTHENTICATED", "details": [{"reason": "ACCESS_TOKEN_TYPE_UNSUPPORTED"}]}},
            )
            with mock.patch.object(llm_mod, "detectar_config_llm", return_value=cfg_gem), mock.patch(
                "urllib.request.urlopen", side_effect=err_401_crivo
            ):
                res = c.passar_pelo_crivo(con, "Como a obsessão atua no pensamento?", modo="auto")
                self.assertEqual(res["modo_analise"], "triagem_local")
                dump_alertas = json.dumps(res["alertas_auditoria"], ensure_ascii=False)
                self.assertIn("ACCESS_TOKEN_TYPE_UNSUPPORTED", dump_alertas)
                self.assertNotIn(fake_aq, dump_alertas)

            # 3) 401 genérico, 403, 404 e 429 sem vazar chave sk-
            fake_sk = "sk-fake-secret-never-leak-12345"
            cfg_oai = llm_mod.ConfigLLM(
                provedor="openai_compat",
                modelo="modelo-invalido",
                base_url="https://api.openai.com/v1",
                api_key=fake_sk,
            )
            for code, esperado in [
                (401, "autenticação"),
                (403, "Acesso negado"),
                (404, "não encontrado"),
                (429, "Limite de requisições"),
            ]:
                err = fazer_http_error(
                    code,
                    "https://api.openai.com/v1/chat/completions",
                    {"error": {"message": f"Bearer {fake_sk} falhou"}},
                )
                with mock.patch("urllib.request.urlopen", side_effect=err):
                    with self.assertRaises(llm_mod.ErroLLM) as ctx:
                        llm_mod.chamar_llm(cfg_oai, "sys", "usr")
                    msg = str(ctx.exception)
                    self.assertIn(str(code), msg)
                    self.assertIn(esperado, msg)
                    self.assertNotIn(fake_sk, msg)
        finally:
            con.close()

    def test_prompt_multi_obra_e_hierarquia(self):
        contexto = {
            "incompativeis_conhecidas": [],
            "nos": [{"id": "PR-OBSESSAO-E-LIVRE-ARBITRIO", "tipo": "Principio", "enunciado": "Enunciado teste"}],
            "nos_expandidos_por_grafo": [],
            "blocos_relacionados_grafo": [
                {
                    "id": "LE-q0474-2",
                    "obra": "LE",
                    "tipo": "resposta",
                    "pergunta_questao": "Os Espíritos têm ação sobre o homem?",
                    "texto": "Sim, atuam sobre o pensamento.",
                },
                {
                    "id": "LE-q0999-2",
                    "obra": "LE",
                    "tipo": "resposta",
                    "pergunta_questao": None,
                    "texto": "Resposta órfã que não deve entrar no prompt.",
                },
            ],
            "blocos_busca_direta": [
                {"id": "OP-p1c02-i0024-2", "obra": "OP", "tipo": "citacao", "texto": "Trecho de Obras Póstumas."},
                {"id": "RE1858-m01-001-1", "obra": "RE-1858", "tipo": "texto", "texto": "Trecho da Revista Espírita."},
            ],
        }
        sistema, usuario = llm_mod._montar_prompts("Obsessão e ação espiritual", contexto)
        self.assertIn("M-HIERARQUIA", sistema)
        self.assertIn("OP", sistema)
        self.assertIn("QEE", sistema)
        self.assertIn("RE-1858", sistema)
        self.assertIn("LE, QEE e OP", sistema)
        self.assertIn("Pentateuco · primário", usuario)
        self.assertIn("Apoio · complementar", usuario)
        self.assertIn("Pergunta original: Os Espíritos têm ação sobre o homem?", usuario)
        self.assertNotIn("LE-q0999-2", usuario)

    def test_casos_adversariais_anti_alucinacao(self):
        con = b.abrir_db(self.db_path)
        try:
            # 1) IDs inventados de OP e RE-* + cobertura_completa: true com afirmação sem lastro
            bruto_adv = {
                "titulo": "Teste adversarial\x00",
                "veredito_geral": "COMPATIVEL_COM_RESSALVAS",
                "confianca": "alta",
                "cobertura_completa": True,
                "afirmacoes_atomicas": [
                    {
                        "id": "A1",
                        "enunciado": "Afirmação com IDs inventados de apoio",
                        "veredito": "COMPATIVEL_COM_RESSALVAS",
                        "confianca": "alta",
                        "explicacao": "Cita IDs inventados.",
                        "blocos_citados": ["RE1858-m99-999-1", "OP-inventado-1"],
                        "nos_citados": ["P-RE1858-FAKE"],
                    }
                ],
            }
            res_adv = llm_mod.validar_resposta_llm(con, bruto_adv)
            self.assertEqual(res_adv["titulo"], "Teste adversarial")
            self.assertEqual(res_adv["veredito_geral"], "NAO_ABORDADO")
            self.assertEqual(res_adv["confianca"], "baixa")
            self.assertFalse(res_adv["cobertura_completa"])
            self.assertEqual(res_adv["afirmacoes_atomicas"][0]["veredito"], "NAO_ABORDADO")
            self.assertTrue(any("RE1858-m99-999-1" in a for a in res_adv["alertas_auditoria"]))
            self.assertTrue(any("cobertura_completa" in a for a in res_adv["alertas_auditoria"]))

            # 2) JSON malformado / truncado -> ErroLLM limpo e fallback seguro no crivo
            cfg = llm_mod.ConfigLLM(
                provedor="openai_compat",
                modelo="modelo-teste",
                base_url="http://localhost:11434/v1",
                api_key="",
            )
            with mock.patch.object(llm_mod, "chamar_llm", return_value='{"titulo": "Truncado", "veredito_geral": "COMPAT'):
                with self.assertRaises(llm_mod.ErroLLM) as ctx:
                    llm_mod.analisar_com_llm(con, cfg, "Teste truncado", {})
                self.assertIn("JSON", str(ctx.exception))

            with mock.patch.object(llm_mod, "detectar_config_llm", return_value=cfg), mock.patch.object(
                llm_mod, "chamar_llm", return_value="Texto solto sem JSON válido"
            ):
                res_fb = c.passar_pelo_crivo(con, "Como atua a prece?", modo="auto")
                self.assertEqual(res_fb["modo_analise"], "triagem_local")
                self.assertTrue(any("JSON" in a for a in res_fb["alertas_auditoria"]))
        finally:
            con.close()

        # 3) Resposta de LE/QEE/OP sem pergunta pareada (ou apenas com pergunta posterior) em fixture SQLite isolada
        mem = sqlite3.connect(":memory:")
        try:
            mem.executescript(
                """
                CREATE TABLE blocos (id TEXT PRIMARY KEY, unidade_id TEXT, obra TEXT, ordem INTEGER, tipo TEXT, texto TEXT);
                CREATE TABLE nos (id TEXT PRIMARY KEY, tipo TEXT, titulo TEXT);
                INSERT INTO blocos VALUES ('LE-q9001-2', 'LE-q9001', 'LE', 2, 'resposta', 'Sim.');
                INSERT INTO blocos VALUES ('QEE-c01-i9001-2', 'QEE-c01-i9001', 'QEE', 2, 'resposta', 'Não.');
                INSERT INTO blocos VALUES ('OP-p2c01-i9001-2', 'OP-p2c01-i9001', 'OP', 2, 'resposta', 'Talvez.');
                INSERT INTO blocos VALUES ('LE-q9002-1', 'LE-q9002', 'LE', 1, 'resposta', 'Resposta antes da pergunta.');
                INSERT INTO blocos VALUES ('LE-q9002-2', 'LE-q9002', 'LE', 2, 'pergunta', 'Pergunta posterior?');
                """
            )
            self.assertFalse(llm_mod._bloco_resposta_tem_pergunta(mem, "LE-q9002", 1))
            bruto_orfa = {
                "titulo": "Resposta sem pergunta",
                "veredito_geral": "COMPATIVEL",
                "confianca": "alta",
                "cobertura_completa": True,
                "afirmacoes_atomicas": [
                    {
                        "id": "A1",
                        "enunciado": "Cita resposta isolada.",
                        "veredito": "COMPATIVEL",
                        "confianca": "alta",
                        "explicacao": "Tentativa sem pergunta original.",
                        "blocos_citados": ["LE-q9001-2", "QEE-c01-i9001-2", "OP-p2c01-i9001-2", "LE-q9002-1"],
                        "nos_citados": [],
                    }
                ],
            }
            v_orfa = llm_mod.validar_resposta_llm(mem, bruto_orfa)
            self.assertEqual(v_orfa["blocos_validos"], [])
            self.assertEqual(v_orfa["veredito_geral"], "NAO_ABORDADO")
            self.assertFalse(v_orfa["cobertura_completa"])
            self.assertTrue(any("sem pergunta/subpergunta pareada" in a for a in v_orfa["alertas_auditoria"]))
        finally:
            mem.close()

    def test_gemini_header_x_goog_api_key_e_normalizacao_modelo(self):
        class _FakeResp:
            def __init__(self, payload: dict):
                self._raw = json.dumps(payload).encode("utf-8")

            def read(self) -> bytes:
                return self._raw

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        capturadas: list[tuple[str, dict[str, str]]] = []

        def fake_urlopen(req, timeout=45):
            headers_norm = {k.lower(): v for k, v in req.header_items()}
            capturadas.append((req.full_url, headers_norm))
            return _FakeResp({"candidates": [{"content": {"parts": [{"text": "{}"}]}}]})

        chave_teste = "AQ.FakeTestKeyHeader12345"
        for modelo_in, modelo_esp in [
            ("google/gemini-3.5-flash-lite", "gemini-3.5-flash-lite"),
            ("models/gemini-4-hydrogen", "gemini-4-hydrogen"),
            ("google/models/gemini-3.5-flash-lite", "gemini-3.5-flash-lite"),
        ]:
            cfg = llm_mod.ConfigLLM(
                provedor="gemini",
                modelo=modelo_in,
                base_url="https://generativelanguage.googleapis.com",
                api_key=chave_teste,
            )
            with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
                out = llm_mod.chamar_llm(cfg, "sys", "usr")
                self.assertEqual(out, "{}")

        self.assertEqual(len(capturadas), 3)
        for (url, headers), (_, modelo_esp) in zip(
            capturadas,
            [
                ("google/gemini-3.5-flash-lite", "gemini-3.5-flash-lite"),
                ("models/gemini-4-hydrogen", "gemini-4-hydrogen"),
                ("google/models/gemini-3.5-flash-lite", "gemini-3.5-flash-lite"),
            ],
        ):
            self.assertEqual(
                url,
                f"https://generativelanguage.googleapis.com/v1beta/models/{modelo_esp}:generateContent",
            )
            self.assertNotIn("?key=", url)
            self.assertEqual(headers.get("x-goog-api-key"), chave_teste)

    def test_precedencia_usuario_sobre_env_e_sem_fallback_silencioso(self):
        env_com_chave = {
            "OPENAI_API_KEY": "sk-env-secret-111",
            "ESPIRITAI_LLM_MODEL": "gpt-4o-mini",
        }
        # Sem user_cfg -> usa .env
        cfg_env = llm_mod.resolver_config_llm(None, env=env_com_chave)
        self.assertIsNotNone(cfg_env)
        self.assertEqual(cfg_env.origem, "env")
        self.assertEqual(cfg_env.api_key, "sk-env-secret-111")

        # Com user_cfg válido -> user_cfg vence .env e ignora base_url do cliente para provedor fixo
        cfg_usr = llm_mod.resolver_config_llm(
            {
                "provider": "gemini",
                "api_key": "AQ.UserKeyOverride999",
                "model": "google/gemini-3.5-flash-lite",
                "base_url": "https://malicioso.exemplo.com",
            },
            env=env_com_chave,
        )
        self.assertIsNotNone(cfg_usr)
        self.assertEqual(cfg_usr.origem, "usuario")
        self.assertEqual(cfg_usr.provedor, "gemini")
        self.assertEqual(cfg_usr.provedor_id, "gemini")
        self.assertEqual(cfg_usr.modelo, "gemini-3.5-flash-lite")
        self.assertEqual(cfg_usr.api_key, "AQ.UserKeyOverride999")
        self.assertEqual(cfg_usr.base_url, "https://generativelanguage.googleapis.com")

        # Sem user_cfg e sem .env -> None
        self.assertIsNone(llm_mod.resolver_config_llm(None, env={}))

        # user_cfg inválido -> ValueError (NUNCA faz fallback silencioso para .env!)
        with self.assertRaises(ValueError):
            llm_mod.resolver_config_llm({"provider": "openai", "api_key": "", "model": "gpt-4o-mini"}, env=env_com_chave)
        with self.assertRaises(ValueError):
            llm_mod.resolver_config_llm({"provider": "invalido", "api_key": "sk-123", "model": "m"}, env=env_com_chave)

    def test_ssrf_url_personalizada_e_origem_mensagens_erro(self):
        # Bloqueia localhost quando permitir_local=False
        with self.assertRaises(ValueError) as ctx_local:
            llm_mod.resolver_config_llm(
                {"provider": "custom", "base_url": "http://localhost:11434/v1", "model": "llama3.1"},
                permitir_local=False,
            )
        self.assertIn("localhost", str(ctx_local.exception).lower())

        # Permite localhost (sem chave) quando permitir_local=True
        cfg_ol = llm_mod.resolver_config_llm(
            {"provider": "custom", "base_url": "http://127.0.0.1:11434/v1/", "model": "llama3.1"},
            permitir_local=True,
        )
        self.assertEqual(cfg_ol.base_url, "http://127.0.0.1:11434/v1")
        self.assertEqual(cfg_ol.api_key, "")

        # Bloqueia HTTP público, file:// e IP privado/metadata mesmo com permitir_local=True
        for bad_url in (
            "http://api.exemplo.com/v1",
            "file:///etc/passwd",
            "https://user:pass@api.exemplo.com/v1",
            "https://api.exemplo.com/v1?x=1",
        ):
            with self.assertRaises(ValueError):
                llm_mod._validar_url_personalizada(bad_url, permitir_local=True)

        with mock.patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("169.254.169.254", 443))]):
            with self.assertRaises(ValueError):
                llm_mod._validar_url_personalizada("https://metadata.exemplo.com/v1", permitir_local=False)

        with mock.patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("10.0.0.5", 443))]):
            with self.assertRaises(ValueError):
                llm_mod._validar_url_personalizada("https://interno.exemplo.com/v1", permitir_local=True)

        # Erro 401 com origem="usuario" aponta para Configurações, não .env
        fake_key = "sk-user-never-leak-777"
        cfg_usr = llm_mod.ConfigLLM(
            provedor="openai_compat",
            provedor_id="openai",
            modelo="gpt-4o-mini",
            base_url="https://api.openai.com/v1",
            api_key=fake_key,
            origem="usuario",
        )
        err = urllib.error.HTTPError(
            url="https://api.openai.com/v1/chat/completions",
            code=401,
            msg="Unauthorized",
            hdrs={},
            fp=io.BytesIO(json.dumps({"error": {"message": f"Invalid key {fake_key}"}}).encode("utf-8")),
        )
        with mock.patch("urllib.request.urlopen", side_effect=err):
            with self.assertRaises(llm_mod.ErroLLM) as ctx:
                llm_mod.chamar_llm(cfg_usr, "sys", "usr")
        self.assertIn("Configurações", str(ctx.exception))
        self.assertNotIn(".env", str(ctx.exception))
        self.assertNotIn(fake_key, str(ctx.exception))

    def test_listar_modelos_e_testar_conexao_sem_expor_chave(self):
        class _FakeResp:
            def __init__(self, payload: dict):
                self._raw = json.dumps(payload).encode("utf-8")

            def read(self) -> bytes:
                return self._raw

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        # Gemini
        gem_payload = {
            "models": [
                {
                    "name": "models/gemini-3.5-flash-lite",
                    "displayName": "Gemini 3.5 Flash Lite",
                    "supportedGenerationMethods": ["generateContent"],
                },
                {
                    "name": "models/text-embedding-004",
                    "displayName": "Embedding",
                    "supportedGenerationMethods": ["embedContent"],
                },
            ]
        }
        with mock.patch("urllib.request.urlopen", return_value=_FakeResp(gem_payload)):
            res_gem = llm_mod.listar_modelos_provedor({"provider": "gemini", "api_key": "AQ.TestListKey123"})
        self.assertEqual([m["id"] for m in res_gem["modelos"]], ["gemini-3.5-flash-lite"])

        # OpenAI (filtra embeddings/tts)
        oai_payload = {
            "data": [
                {"id": "gpt-4o-mini"},
                {"id": "text-embedding-3-small"},
                {"id": "whisper-1"},
            ]
        }
        with mock.patch("urllib.request.urlopen", return_value=_FakeResp(oai_payload)):
            res_oai = llm_mod.listar_modelos_provedor({"provider": "openai", "api_key": "sk-test-list-456"})
        self.assertEqual([m["id"] for m in res_oai["modelos"]], ["gpt-4o-mini"])

        # Teste de conexão OpenAI detecta modelo ausente
        with mock.patch("urllib.request.urlopen", return_value=_FakeResp({"data": [{"id": "gpt-4o-mini"}]})):
            ok_res = llm_mod.testar_conexao_llm(
                {"provider": "openai", "api_key": "sk-test-789", "model": "gpt-4o-mini"}
            )
            self.assertTrue(ok_res["ok"])
        with mock.patch("urllib.request.urlopen", return_value=_FakeResp({"data": [{"id": "gpt-4o-mini"}]})):
            miss_res = llm_mod.testar_conexao_llm(
                {"provider": "openai", "api_key": "sk-test-789", "model": "modelo-que-nao-existe"}
            )
            self.assertFalse(miss_res["ok"])
            self.assertFalse(miss_res["modelo_encontrado"])


if __name__ == "__main__":
    unittest.main()
