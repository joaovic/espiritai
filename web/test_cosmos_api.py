#!/usr/bin/env python3
"""Testes unitários, de integração e E2E da API e UI Cosmos 3D (Slice S4).

Cobre UT-010, IT-001, IT-002, IT-003, E2E-001 e smoke do modo headless ?cosmos_render=1.
Zero dependências externas (usa Python stdlib, Node.js v24 WebSocket nativo e Chromium local).

Uso:
    python3 -m unittest web/test_cosmos_api.py -v
"""

from __future__ import annotations

import glob
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from web import servidor as srv_mod  # noqa: E402

DB_LOCAL = RAIZ / "build" / "espiritai.db"
ROTEIRO_PATH = RAIZ / "video" / "roteiro_canone.json"


def _encontrar_chromium() -> str | None:
    env_bin = os.environ.get("ESPIRITAI_CHROMIUM_BIN")
    if env_bin and Path(env_bin).is_file():
        return env_bin
    for padrao in (
        "/home/joao/.cache/ms-playwright/chromium-*/chrome-linux*/chrome",
        str(Path.home() / ".cache/ms-playwright/chromium-*/chrome-linux*/chrome"),
    ):
        encontrados = sorted(glob.glob(padrao))
        for cand in encontrados:
            if Path(cand).is_file():
                return cand
    for nome in ("chromium", "chromium-browser", "google-chrome"):
        achado = shutil.which(nome)
        if achado:
            return achado
    return None


def _http_request(
    base: str,
    path: str,
    method: str = "GET",
    headers: dict[str, str] | None = None,
) -> tuple[int, dict[str, str], bytes]:
    req = urllib.request.Request(f"{base}{path}", method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
    except urllib.error.HTTPError as err:
        try:
            return err.code, {k.lower(): v for k, v in err.headers.items()}, err.read()
        finally:
            err.close()


class TestCosmosPrefsUnit(unittest.TestCase):
    """UT-010: filtragem epistemológica, ocultação total de overlay e localStorage resiliente."""

    def test_ut010_filtros_e_localstorage_resiliente(self):
        script = r"""
import assert from "node:assert/strict";
import {
  COSMOS_NARRATION_ENABLED,
  COSMOS_PREFS_STORAGE_KEY,
  DEFAULT_COSMOS_PREFS,
  isN2Reference,
  normalizeCosmosPrefs,
  loadCosmosPrefs,
  saveCosmosPrefs,
  filterActReferences,
  formatCosmosTime,
  getCosmosRenderMode,
  getCosmosRenderDimensions,
} from "./web/static/cosmos_prefs.js";

assert.equal(COSMOS_PREFS_STORAGE_KEY, "espiritai_cosmos_prefs");
assert.equal(COSMOS_NARRATION_ENABLED, true);
assert.equal(DEFAULT_COSMOS_PREFS.rotulos_ativos, true);
assert.equal(DEFAULT_COSMOS_PREFS.narracao_ativa, true);
assert.equal(DEFAULT_COSMOS_PREFS.filtro_referencias, "completo");
assert.equal(DEFAULT_COSMOS_PREFS.modo_camera, "guiada");

// N2 detection
for (const n2 of ["ACL-c03-s03-2", "P-ACL-C03-S03-A", "C-GOVERNADOR-PLANETARIO", "C-EXILIO-PLANETARIO", "T9", "T10", "T11"]) {
  assert.equal(isN2Reference(n2), true, `Esperava N2 para ${n2}`);
}
for (const n1 of ["P-AG-C11-0043-A", "LE-q0080-2", "PR-PLURALIDADE-MUNDOS", "T1"]) {
  assert.equal(isN2Reference(n1), false, `Esperava N1 para ${n1}`);
}

const act3 = {
  id: "ATO_3",
  eh_sintese_cosmologica: false,
  referencias_n1: ["P-AG-C11-0043-A", "LE-q0176-2", "T9", "ACL-c03-s03-2"],
  referencias_n2: ["C-EXILIO-PLANETARIO", "ACL-c03-s03-2", "T9", "T10", "T11"],
};

// Completo inclui N1 + N2 (sem duplicar e sem vazar N2 no rótulo N1)
const full = filterActReferences(act3, "completo", true);
assert.equal(full.showOverlay, true);
assert.equal(full.showChips, true);
assert.equal(full.showSynthesisBadge, false);
const fullIds = full.refs.map((r) => r.id);
assert.ok(fullIds.includes("P-AG-C11-0043-A"));
assert.ok(fullIds.includes("ACL-c03-s03-2"));
assert.ok(fullIds.includes("T9"));
assert.equal(fullIds.filter((x) => x === "ACL-c03-s03-2").length, 1);

// Apenas N1 omite estritamente ACL-*, P-ACL-*, C-EXILIO-PLANETARIO, C-GOVERNADOR-PLANETARIO, T9-T11
const onlyN1 = filterActReferences(act3, "n1", true);
assert.equal(onlyN1.showOverlay, true);
assert.equal(onlyN1.showChips, true);
assert.equal(onlyN1.showSynthesisBadge, false);
const n1Ids = onlyN1.refs.map((r) => r.id);
assert.deepEqual(n1Ids, ["P-AG-C11-0043-A", "LE-q0176-2"]);
for (const forbidden of ["ACL-", "P-ACL-", "C-GOVERNADOR-PLANETARIO", "C-EXILIO-PLANETARIO", "T9", "T10", "T11"]) {
  assert.ok(!n1Ids.some((id) => id === forbidden || id.startsWith(forbidden)));
}

// Oculto oculta chips mas mantém overlay
const oculto = filterActReferences(act3, "oculto", true);
assert.equal(oculto.showOverlay, true);
assert.equal(oculto.showChips, false);
assert.deepEqual(oculto.refs, []);

// rotulos_ativos = false oculta tudo
const clean = filterActReferences(act3, "completo", false);
assert.equal(clean.showOverlay, false);
assert.equal(clean.showChips, false);
assert.equal(clean.showSynthesisBadge, false);
assert.deepEqual(clean.refs, []);

// Síntese cosmológica apenas em completo + eh_sintese_cosmologica=true
const act6 = { id: "ATO_6", eh_sintese_cosmologica: true, referencias_n1: ["P-AG-C06-0015-A"], referencias_n2: ["C-GOVERNADOR-PLANETARIO"] };
assert.equal(filterActReferences(act6, "completo", true).showSynthesisBadge, true);
assert.equal(filterActReferences(act6, "n1", true).showSynthesisBadge, false);
assert.equal(filterActReferences(act6, "oculto", true).showSynthesisBadge, false);
assert.equal(filterActReferences(act6, "completo", false).showSynthesisBadge, false);

// localStorage em memória
const mem = new Map();
const mockStorage = {
  getItem: (k) => (mem.has(k) ? mem.get(k) : null),
  setItem: (k, v) => mem.set(k, String(v)),
};
assert.equal(saveCosmosPrefs({ rotulos_ativos: false, narracao_ativa: false, filtro_referencias: "n1", modo_camera: "livre" }, mockStorage), true);
const loaded = loadCosmosPrefs(mockStorage);
assert.deepEqual(loaded, { rotulos_ativos: false, narracao_ativa: false, filtro_referencias: "n1", modo_camera: "livre" });
assert.equal(JSON.parse(mem.get(COSMOS_PREFS_STORAGE_KEY)).narracao_ativa, false);
assert.equal(saveCosmosPrefs({ rotulos_ativos: false, narracao_ativa: true, filtro_referencias: "n1", modo_camera: "livre" }, mockStorage), true);
assert.equal(loadCosmosPrefs(mockStorage).narracao_ativa, true);

// JSON corrompido -> fallback seguro
mem.set(COSMOS_PREFS_STORAGE_KEY, "{invalido");
assert.deepEqual(loadCosmosPrefs(mockStorage), DEFAULT_COSMOS_PREFS);

// localStorage bloqueado (SecurityError) -> não lança exceção
const throwingStorage = {
  getItem: () => { throw new Error("SecurityError"); },
  setItem: () => { throw new Error("QuotaExceededError"); },
};
assert.deepEqual(loadCosmosPrefs(throwingStorage), DEFAULT_COSMOS_PREFS);
assert.equal(saveCosmosPrefs({ narracao_ativa: true }, throwingStorage), false);

// Utilitários
assert.deepEqual(normalizeCosmosPrefs({ filtro_referencias: "invalido", narracao_ativa: "sim" }), DEFAULT_COSMOS_PREFS);
assert.equal(formatCosmosTime(0), "0:00");
assert.equal(formatCosmosTime(95), "1:35");
assert.equal(formatCosmosTime(270), "4:30");
assert.equal(getCosmosRenderMode("?cosmos_render=1&width=1280&height=720"), true);
assert.equal(getCosmosRenderMode("?foo=bar"), false);
assert.deepEqual(getCosmosRenderDimensions("?cosmos_render=1&width=1920&height=1080", 800, 600), { width: 1920, height: 1080 });
assert.deepEqual(getCosmosRenderDimensions("?width=-5&height=abc", 800, 600), { width: 800, height: 600 });
console.log("UT-010 OK");
"""
        proc = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            cwd=RAIZ,
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(proc.returncode, 0, f"stderr={proc.stderr}\nstdout={proc.stdout}")
        self.assertIn("UT-010 OK", proc.stdout)


class TestCosmosAPIIntegration(unittest.TestCase):
    """IT-001, IT-002 e IT-003 contra EspiritAIHandler em porta efêmera."""

    @classmethod
    def setUpClass(cls):
        if not DB_LOCAL.is_file():
            raise unittest.SkipTest("build/espiritai.db ausente; rode python3 ferramentas/compilar.py")
        cls._video_tmp = tempfile.TemporaryDirectory()
        cls.video_dir = Path(cls._video_tmp.name)
        cls.server = srv_mod.criar_servidor(
            "127.0.0.1",
            0,
            DB_LOCAL,
            silencioso=True,
            roteiro_path=ROTEIRO_PATH,
            video_dir=cls.video_dir,
        )
        cls.port = cls.server.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        cls._video_tmp.cleanup()

    def _limpar_video_dir(self):
        for item in self.video_dir.iterdir():
            if item.is_file():
                item.unlink()

    def test_it001_proposicoes_n1_e_pergunta_pareada(self):
        for no_id in ("P-LE-0080-A", "P-AG-C06-0015-A", "P-AG-C11-0043-A"):
            st, _, raw = _http_request(self.base, f"/api/nos/{no_id}")
            self.assertEqual(st, 200, f"Falhou em {no_id}")
            no = json.loads(raw.decode("utf-8"))
            self.assertEqual(no["id"], no_id)
            self.assertEqual(int(no["nivel_autoridade"]), 1)
            self.assertEqual(int(no["dados"]["fonte"]["nivel"]), 1)

        st_b, _, raw_b = _http_request(self.base, "/api/blocos/LE-q0080-2")
        self.assertEqual(st_b, 200)
        bl = json.loads(raw_b.decode("utf-8"))
        ids_ctx = [x["id"] for x in bl.get("contexto", [])]
        self.assertIn("LE-q0080-1", ids_ctx)
        self.assertIn("LE-q0080-2", ids_ctx)
        self.assertLess(ids_ctx.index("LE-q0080-1"), ids_ctx.index("LE-q0080-2"))

    def test_it002_roteiro_7_atos_e_integridade_sqlite(self):
        st, hdrs, raw = _http_request(self.base, "/api/cosmos/roteiro")
        self.assertEqual(st, 200)
        self.assertIn("application/json", hdrs.get("content-type", ""))
        data = json.loads(raw.decode("utf-8"))
        self.assertEqual(data["duracao_segundos"], 270)
        self.assertIn("status", data)
        atos = data["atos"]
        self.assertEqual(len(atos), 7)

        # Verifica continuidade 0..270
        cursor = 0
        for idx, ato in enumerate(atos, start=1):
            self.assertEqual(ato["ordem"], idx)
            self.assertEqual(ato["inicio_s"], cursor)
            self.assertGreater(ato["fim_s"], ato["inicio_s"])
            cursor = ato["fim_s"]
        self.assertEqual(cursor, 270)

        # Todos os IDs em referencias_n1 e referencias_n2 existem no SQLite
        con = sqlite3.connect(str(DB_LOCAL))
        try:
            cur = con.cursor()
            nos_ids = {r[0] for r in cur.execute("SELECT id FROM nos")}
            blocos_ids = {r[0] for r in cur.execute("SELECT id FROM blocos")}
        finally:
            con.close()

        for ato in atos:
            for ref in ato.get("referencias_n1", []) + ato.get("referencias_n2", []):
                self.assertTrue(
                    ref in nos_ids or ref in blocos_ids,
                    f"Referência inexistente no SQLite ({ato['id']}): {ref}",
                )

    def test_it002_roteiro_404_quando_ausente(self):
        ausente = self.video_dir / "roteiro_inexistente.json"
        srv = srv_mod.criar_servidor(
            "127.0.0.1",
            0,
            DB_LOCAL,
            silencioso=True,
            roteiro_path=ausente,
            video_dir=self.video_dir,
        )
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            st, _, raw = _http_request(f"http://127.0.0.1:{srv.server_address[1]}", "/api/cosmos/roteiro")
            self.assertEqual(st, 404)
            body = json.loads(raw.decode("utf-8"))
            self.assertEqual(body["status"], 404)
        finally:
            srv.shutdown()
            srv.server_close()
            t.join(timeout=5)

    def test_it003_status_midia_range_head_e_whitelist(self):
        self._limpar_video_dir()

        # 1) Diretório vazio
        st, _, raw = _http_request(self.base, "/api/cosmos/status")
        self.assertEqual(st, 200)
        status = json.loads(raw.decode("utf-8"))
        self.assertTrue(status["roteiro_disponivel"])
        self.assertFalse(status["trilha_orquestral_disponivel"])
        self.assertFalse(status["trilha_narrada_disponivel"])
        self.assertFalse(status["video_master_disponivel"])
        self.assertFalse(status["video_preview_disponivel"])
        self.assertFalse(status["video_disponivel"])
        self.assertFalse(status["legendas_disponiveis"])
        self.assertEqual(status["legendas"], {})
        self.assertEqual(status["urls"]["video_mp4"], "/api/cosmos/midia/video")

        # Mídia ausente -> 404 JSON explicativo
        st_m, _, raw_m = _http_request(self.base, "/api/cosmos/midia/video")
        self.assertEqual(st_m, 404)
        body_m = json.loads(raw_m.decode("utf-8"))
        self.assertIn("Mídia ainda não gerada: video", body_m["erro"])

        # Whitelist fechada / path traversal -> 404 JSON
        for ataque in (
            "/api/cosmos/midia/..%2F.env",
            "/api/cosmos/midia/..%2F..%2F.env",
            "/api/cosmos/midia/desconhecido",
            "/api/cosmos/midia/trilha_orquestral/extra",
        ):
            st_a, hdrs_a, raw_a = _http_request(self.base, ataque)
            self.assertEqual(st_a, 404, f"Esperava 404 para {ataque}")
            self.assertIn("application/json", hdrs_a.get("content-type", ""))
            body_a = json.loads(raw_a.decode("utf-8"))
            self.assertIn("Recurso de mídia desconhecido", body_a["erro"])

        # 2) Popula arquivos sintéticos (incluindo fallback preview e .wav)
        conteudo_mp4 = bytes(range(256)) * 16  # 4096 bytes
        conteudo_wav = b"RIFF" + (b"\x01\x02\x03\x04" * 512)
        (self.video_dir / "sinfonia_das_moradas_preview_720p30.mp4").write_bytes(conteudo_mp4)
        (self.video_dir / "trilha_orquestral.wav").write_bytes(conteudo_wav)

        st2, _, raw2 = _http_request(self.base, "/api/cosmos/status")
        self.assertEqual(st2, 200)
        status2 = json.loads(raw2.decode("utf-8"))
        self.assertTrue(status2["trilha_orquestral_disponivel"])
        self.assertFalse(status2["trilha_narrada_disponivel"])
        self.assertFalse(status2["video_master_disponivel"])
        self.assertTrue(status2["video_preview_disponivel"])
        self.assertTrue(status2["video_disponivel"])

        # Fallback preview 200 completo + HEAD
        st_full, hdrs_full, body_full = _http_request(self.base, "/api/cosmos/midia/video")
        self.assertEqual(st_full, 200)
        self.assertEqual(hdrs_full.get("content-type"), "video/mp4")
        self.assertEqual(hdrs_full.get("accept-ranges"), "bytes")
        self.assertEqual(len(body_full), len(conteudo_mp4))
        self.assertEqual(body_full, conteudo_mp4)

        st_head, hdrs_head, body_head = _http_request(self.base, "/api/cosmos/midia/video", method="HEAD")
        self.assertEqual(st_head, 200)
        self.assertEqual(hdrs_head.get("content-type"), "video/mp4")
        self.assertEqual(int(hdrs_head.get("content-length", "0")), len(conteudo_mp4))
        self.assertEqual(body_head, b"")

        # Range 206 Partial Content: bytes=0-1023
        st_r, hdrs_r, body_r = _http_request(
            self.base,
            "/api/cosmos/midia/video",
            headers={"Range": "bytes=0-1023"},
        )
        self.assertEqual(st_r, 206)
        self.assertEqual(hdrs_r.get("content-range"), f"bytes 0-1023/{len(conteudo_mp4)}")
        self.assertEqual(int(hdrs_r.get("content-length", "0")), 1024)
        self.assertEqual(body_r, conteudo_mp4[:1024])

        # Range inválido -> 416
        st_416, hdrs_416, _ = _http_request(
            self.base,
            "/api/cosmos/midia/video",
            headers={"Range": f"bytes={len(conteudo_mp4) + 10}-{len(conteudo_mp4) + 20}"},
        )
        self.assertEqual(st_416, 416)
        self.assertEqual(hdrs_416.get("content-range"), f"bytes */{len(conteudo_mp4)}")

        # Áudio WAV fallback e precedência de master MP4 / M4A
        st_w, hdrs_w, _ = _http_request(self.base, "/api/cosmos/midia/trilha_orquestral")
        self.assertEqual(st_w, 200)
        self.assertEqual(hdrs_w.get("content-type"), "audio/wav")

        conteudo_m4a = b"\x00\x00\x00\x18ftypM4A " + b"\xaa" * 64
        (self.video_dir / "trilha_orquestral.m4a").write_bytes(conteudo_m4a)
        st_m4a, hdrs_m4a, body_m4a = _http_request(self.base, "/api/cosmos/midia/trilha_orquestral")
        self.assertEqual(st_m4a, 200)
        self.assertEqual(hdrs_m4a.get("content-type"), "audio/mp4")
        self.assertEqual(body_m4a, conteudo_m4a)

        conteudo_master = b"MASTER" * 300
        (self.video_dir / "sinfonia_das_moradas_1080p60.mp4").write_bytes(conteudo_master)
        st_mst, _, body_mst = _http_request(self.base, "/api/cosmos/midia/video")
        self.assertEqual(st_mst, 200)
        self.assertEqual(body_mst, conteudo_master)

        # ES modules servidos com MIME JavaScript válido
        for js_file in ("/cosmos_engine.js", "/cosmos_audio.js", "/cosmos_prefs.js", "/app.js"):
            st_j, hdrs_j, _ = _http_request(self.base, js_file)
            self.assertEqual(st_j, 200)
            self.assertIn("javascript", hdrs_j.get("content-type", ""))

    def test_it006_legendas_srt_para_vtt_streaming(self):
        """IT-006: serve as 3 legendas convertidas para WebVTT (UTF-8, Range não necessário) e valida whitelist."""
        self._limpar_video_dir()

        # Ausente -> 404 JSON explicativo com comando de geração
        st_404, hdrs_404, raw_404 = _http_request(self.base, "/api/cosmos/legendas/poetica.vtt")
        self.assertEqual(st_404, 404)
        self.assertIn("application/json", hdrs_404.get("content-type", ""))
        body_404 = json.loads(raw_404.decode("utf-8"))
        self.assertIn("Legenda ainda não gerada: poetica", body_404["erro"])

        # Whitelist fechada / path traversal -> 404 JSON
        for ataque in (
            "/api/cosmos/legendas/..%2F.env",
            "/api/cosmos/legendas/desconhecida.vtt",
            "/api/cosmos/legendas/poetica/extra.vtt",
        ):
            st_a, hdrs_a, raw_a = _http_request(self.base, ataque)
            self.assertEqual(st_a, 404, f"Esperava 404 para {ataque}")
            self.assertIn("application/json", hdrs_a.get("content-type", ""))
            body_a = json.loads(raw_a.decode("utf-8"))
            self.assertIn("Legenda desconhecida", body_a["erro"])

        # SRT real (BOM + CRLF + timestamps com vírgula) convertido para WebVTT
        srt = (
            "\ufeff1\r\n"
            "00:00:00,000 --> 00:03:25,000\r\n"
            "Ato 6 — Da Esfera Planetária a Laniakea\r\n"
            "Escala: Terra → Sistema Solar → Braço de Órion\r\n"
        )
        (self.video_dir / "legendas_poetica.srt").write_text(srt, encoding="utf-8")
        (self.video_dir / "legendas_n1.srt").write_text(srt, encoding="utf-8")
        (self.video_dir / "legendas_completa.srt").write_text(srt, encoding="utf-8")

        st_vtt, hdrs_vtt, raw_vtt = _http_request(self.base, "/api/cosmos/legendas/poetica.vtt")
        self.assertEqual(st_vtt, 200)
        self.assertEqual(hdrs_vtt.get("content-type"), "text/vtt; charset=utf-8")
        vtt = raw_vtt.decode("utf-8")
        self.assertTrue(vtt.startswith("WEBVTT\n\n"))
        self.assertIn("00:00:00.000 --> 00:03:25.000", vtt)
        self.assertNotIn("00:00:00,000", vtt)
        self.assertIn("Terra → Sistema Solar → Braço de Órion", vtt)
        self.assertNotIn("\ufeff", vtt)

        # HEAD retorna cabeçalhos sem corpo
        st_h, hdrs_h, raw_h = _http_request(self.base, "/api/cosmos/legendas/poetica.vtt", method="HEAD")
        self.assertEqual(st_h, 200)
        self.assertEqual(hdrs_h.get("content-type"), "text/vtt; charset=utf-8")
        self.assertEqual(int(hdrs_h.get("content-length", "0")), len(raw_vtt))
        self.assertEqual(raw_h, b"")

        # Sem extensão .vtt também é aceito pela whitelist
        st_sem, hdrs_sem, raw_sem = _http_request(self.base, "/api/cosmos/legendas/n1")
        self.assertEqual(st_sem, 200)
        self.assertEqual(hdrs_sem.get("content-type"), "text/vtt; charset=utf-8")
        self.assertEqual(raw_sem, raw_vtt)

        # Status expõe as URLs das legendas disponíveis
        st_s, _, raw_s = _http_request(self.base, "/api/cosmos/status")
        self.assertEqual(st_s, 200)
        status = json.loads(raw_s.decode("utf-8"))
        self.assertTrue(status["legendas_disponiveis"])
        self.assertEqual(status["legendas"], {
            "poetica": "/api/cosmos/legendas/poetica.vtt",
            "n1": "/api/cosmos/legendas/n1.vtt",
            "completa": "/api/cosmos/legendas/completa.vtt",
        })


class TestCosmosE2EChromium(unittest.TestCase):
    """E2E-001 (6 passos) + smoke determinístico ?cosmos_render=1 em Chromium headless real."""

    @classmethod
    def setUpClass(cls):
        cls.chromium = _encontrar_chromium()
        if not cls.chromium:
            raise unittest.SkipTest("Chromium headless não encontrado")
        if not DB_LOCAL.is_file():
            raise unittest.SkipTest("build/espiritai.db ausente; rode python3 ferramentas/compilar.py")
        cls._video_tmp = tempfile.TemporaryDirectory()
        cls.server = srv_mod.criar_servidor(
            "127.0.0.1",
            0,
            DB_LOCAL,
            silencioso=True,
            roteiro_path=ROTEIRO_PATH,
            video_dir=Path(cls._video_tmp.name),
        )
        cls.port = cls.server.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        cls._video_tmp.cleanup()

    def test_e2e001_cosmos_interativo_e_modo_render_headless(self):
        node_script = r"""
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const BASE = process.env.COSMOS_TEST_BASE;
const CHROME = process.env.COSMOS_TEST_CHROME;
const VIDEO_DIR = process.env.COSMOS_TEST_VIDEO_DIR;

const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), "espiritai-e2e-"));
const chromeArgs = [
  "--headless=new",
  "--no-sandbox",
  "--disable-dev-shm-usage",
  "--disable-gpu-sandbox",
  "--ignore-gpu-blocklist",
  "--use-gl=angle",
  "--use-angle=swiftshader-webgl",
  "--enable-unsafe-swiftshader",
  "--remote-debugging-port=0",
  `--user-data-dir=${userDataDir}`,
  "--window-size=1280,720",
  "about:blank",
];

const chrome = spawn(CHROME, chromeArgs, { stdio: ["ignore", "ignore", "pipe"] });
let devToolsUrl = "";
await new Promise((resolve, reject) => {
  const timer = setTimeout(() => reject(new Error("Timeout aguardando DevTools WS")), 15000);
  chrome.stderr.on("data", (chunk) => {
    const txt = chunk.toString();
    const m = txt.match(/DevTools listening on (ws:\/\/[^\s]+)/);
    if (m && !devToolsUrl) {
      devToolsUrl = m[1];
      clearTimeout(timer);
      resolve();
    }
  });
  chrome.once("exit", (code) => {
    clearTimeout(timer);
    reject(new Error(`Chromium encerrou prematuramente com código ${code}`));
  });
});

class CDPClient {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.nextId = 1;
    this.pending = new Map();
    this.errors = [];
    this.ws.addEventListener("message", (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(msg.error.message || JSON.stringify(msg.error)));
        else resolve(msg.result);
      } else if (msg.method === "Runtime.exceptionThrown") {
        this.errors.push(`exception: ${msg.params?.exceptionDetails?.text || "unknown"}`);
      } else if (msg.method === "Runtime.consoleAPICalled" && msg.params?.type === "error") {
        const args = (msg.params.args || []).map((a) => a.value ?? a.description ?? "").join(" ");
        this.errors.push(`console.error: ${args}`);
      }
    });
  }
  async open() {
    if (this.ws.readyState === WebSocket.OPEN) return;
    await new Promise((resolve, reject) => {
      this.ws.addEventListener("open", resolve, { once: true });
      this.ws.addEventListener("error", reject, { once: true });
    });
  }
  send(method, params = {}) {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  async eval(expression) {
    const res = await this.send("Runtime.evaluate", {
      expression,
      awaitPromise: true,
      returnByValue: true,
    });
    if (res.exceptionDetails) {
      throw new Error(`Eval error: ${res.exceptionDetails.text} ${res.exceptionDetails.exception?.description || ""}`);
    }
    return res.result?.value;
  }
  close() {
    this.ws.close();
  }
}

async function waitFor(cdp, expr, timeoutMs = 15000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    const ok = await cdp.eval(expr);
    if (ok) return ok;
    await new Promise((r) => setTimeout(r, 80));
  }
  throw new Error(`Timeout aguardando condição: ${expr}`);
}

let cdp = null;
try {
  const portMatch = devToolsUrl.match(/:(\d+)\//);
  const targetsResp = await fetch(`http://127.0.0.1:${portMatch[1]}/json/list`);
  const targets = await targetsResp.json();
  const pageTarget = targets.find((t) => t.type === "page");
  assert.ok(pageTarget?.webSocketDebuggerUrl, "Página inicial CDP não encontrada");

  cdp = new CDPClient(pageTarget.webSocketDebuggerUrl);
  await cdp.open();
  await cdp.send("Page.enable");
  await cdp.send("Runtime.enable");
  await cdp.send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false });

  // ----- E2E-001: Aba #cosmos interativa -----
  await cdp.send("Page.navigate", { url: `${BASE}/#cosmos` });
  await waitFor(cdp, `Boolean(document.getElementById("view-cosmos") && !document.getElementById("view-cosmos").hidden && document.querySelectorAll("#cosmos-refs .ref-chip").length > 0 && window.__cosmosEngineInfo)`);

  // Passo 1: estado inicial
  const step1 = await cdp.eval(`({
    viewVisible: !document.getElementById("view-cosmos").hidden,
    labelsPressed: document.getElementById("cosmos-toggle-labels").getAttribute("aria-pressed"),
    narrationPressed: document.getElementById("cosmos-toggle-narration").getAttribute("aria-pressed"),
    narrationHidden: document.getElementById("cosmos-toggle-narration").hidden,
    refsCount: document.querySelectorAll("#cosmos-refs .ref-chip").length,
    dlHidden: document.getElementById("cosmos-download-mp4").hidden,
  })`);
  assert.equal(step1.viewVisible, true);
  assert.equal(step1.labelsPressed, "true");
  assert.equal(step1.narrationPressed, "true");
  assert.equal(step1.narrationHidden, false);
  assert.ok(step1.refsCount > 0);
  assert.equal(step1.dlHidden, true);

  // Atalho N alterna a narração (ON -> OFF -> ON)
  await cdp.eval(`window.dispatchEvent(new KeyboardEvent("keydown", { key: "n", bubbles: true, cancelable: true }))`);
  assert.equal(await cdp.eval(`document.getElementById("cosmos-toggle-narration").getAttribute("aria-pressed")`), "false");
  await cdp.eval(`window.dispatchEvent(new KeyboardEvent("keydown", { key: "n", bubbles: true, cancelable: true }))`);
  assert.equal(await cdp.eval(`document.getElementById("cosmos-toggle-narration").getAttribute("aria-pressed")`), "true");

  // Passo 2: desativar Rótulos & Legendas
  await cdp.eval(`document.getElementById("cosmos-toggle-labels").click()`);
  const step2 = await cdp.eval(`({
    pressed: document.getElementById("cosmos-toggle-labels").getAttribute("aria-pressed"),
    overlayHidden: document.getElementById("cosmos-overlay").hidden,
    refsHidden: document.getElementById("cosmos-refs").hidden,
  })`);
  assert.equal(step2.pressed, "false");
  assert.equal(step2.overlayHidden, true);
  assert.equal(step2.refsHidden, true);

  // Passo 3: reativar rótulos, navegar para Ato III (t=80..130s) e selecionar "n1"
  await cdp.eval(`
    document.getElementById("cosmos-toggle-labels").click();
    document.querySelector('#cosmos-timeline [data-cosmos-act-idx="2"]').click();
    const sel = document.getElementById("cosmos-select-refs");
    sel.value = "n1";
    sel.dispatchEvent(new Event("change", { bubbles: true }));
  `);
  const step3 = await cdp.eval(`({
    actPill: document.getElementById("cosmos-act-pill").textContent,
    chipIds: Array.from(document.querySelectorAll("#cosmos-refs .ref-chip")).map((el) => el.dataset.inspectRef),
    epistemicText: document.getElementById("cosmos-epistemic-note").textContent,
    epistemicHidden: document.getElementById("cosmos-epistemic-note").hidden,
  })`);
  assert.ok(step3.actPill.includes("Ato III"), `Ato esperado III, veio: ${step3.actPill}`);
  assert.ok(step3.chipIds.includes("P-AG-C11-0043-A"));
  assert.ok(!step3.chipIds.includes("ACL-c03-s03-2"));
  assert.ok(!step3.chipIds.includes("T9"));
  assert.equal(step3.epistemicHidden, false);
  for (const forbiddenN2 of ["A Caminho da Luz", "ACL-", "T9", "T10", "T11", "C-GOVERNADOR-PLANETARIO", "C-EXILIO-PLANETARIO"]) {
    assert.ok(!step3.epistemicText.includes(forbiddenN2), `Nota N1 não pode conter ${forbiddenN2}: ${step3.epistemicText}`);
  }

  // REV-003: Espaço em botão focado não deve iniciar reprodução
  await cdp.eval(`
    const btn = document.getElementById("cosmos-toggle-labels");
    btn.focus();
    btn.dispatchEvent(new KeyboardEvent("keydown", { key: " ", bubbles: true, cancelable: true }));
  `);
  assert.equal(await cdp.eval(`document.getElementById("cosmos-play-btn").getAttribute("aria-pressed")`), "false");

  // Passo 4: clicar no chip P-AG-C11-0043-A abre #drawer-sheet com texto de A Gênese
  await cdp.eval(`document.querySelector('#cosmos-refs [data-inspect-ref="P-AG-C11-0043-A"]').click()`);
  await waitFor(cdp, `!document.getElementById("drawer-sheet").hidden && document.getElementById("drawer-body").textContent.includes("A Gênese")`);
  // REV-003: atalhos de #cosmos devem ser ignorados enquanto #drawer-sheet estiver aberto
  await cdp.eval(`
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "l", bubbles: true, cancelable: true }));
    window.dispatchEvent(new KeyboardEvent("keydown", { key: " ", bubbles: true, cancelable: true }));
  `);
  assert.equal(await cdp.eval(`document.getElementById("cosmos-toggle-labels").getAttribute("aria-pressed")`), "true");
  assert.equal(await cdp.eval(`document.getElementById("cosmos-play-btn").getAttribute("aria-pressed")`), "false");
  const drawerText = await cdp.eval(`document.getElementById("drawer-body").textContent`);
  assert.ok(drawerText.includes("P-AG-C11-0043-A"));
  assert.ok(drawerText.includes("A Gênese"));
  assert.ok(drawerText.includes("emigrações e imigrações coletivas"));
  await cdp.eval(`document.getElementById("drawer-close-btn").click()`);

  // Passo 5: Câmera Livre 3D -> Retomar Câmera Guiada
  await cdp.eval(`document.getElementById("cosmos-toggle-free-cam").click()`);
  const step5Free = await cdp.eval(`({
    freePressed: document.getElementById("cosmos-toggle-free-cam").getAttribute("aria-pressed"),
    resumeHidden: document.getElementById("cosmos-resume-guided-btn").hidden,
  })`);
  assert.equal(step5Free.freePressed, "true");
  assert.equal(step5Free.resumeHidden, false);

  await cdp.eval(`document.getElementById("cosmos-resume-guided-btn").click()`);
  const step5Guided = await cdp.eval(`({
    freePressed: document.getElementById("cosmos-toggle-free-cam").getAttribute("aria-pressed"),
    resumeHidden: document.getElementById("cosmos-resume-guided-btn").hidden,
  })`);
  assert.equal(step5Guided.freePressed, "false");
  assert.equal(step5Guided.resumeHidden, true);

  // Passo 6: iniciar reprodução e mudar para #crivo -> pausa imediata
  await cdp.eval(`document.getElementById("cosmos-play-btn").click()`);
  assert.equal(await cdp.eval(`document.getElementById("cosmos-play-btn").getAttribute("aria-pressed")`), "true");
  await cdp.eval(`document.getElementById("tab-btn-crivo").click()`);
  const step6 = await cdp.eval(`({
    crivoVisible: !document.getElementById("view-crivo").hidden,
    cosmosHidden: document.getElementById("view-cosmos").hidden,
    playPressed: document.getElementById("cosmos-play-btn").getAttribute("aria-pressed"),
  })`);
  assert.equal(step6.crivoVisible, true);
  assert.equal(step6.cosmosHidden, true);
  assert.equal(step6.playPressed, "false");

  // ----- Player de streaming local (cinema) + legenda WebVTT -----
  fs.writeFileSync(
    path.join(VIDEO_DIR, "sinfonia_das_moradas_preview_720p30.mp4"),
    Buffer.from("00000018667479706d70343200000000", "hex")
  );
  fs.writeFileSync(
    path.join(VIDEO_DIR, "legendas_poetica.srt"),
    "1\n00:00:00,000 --> 00:00:40,000\nAto 1 — Teste de legenda\n"
  );
  await cdp.send("Page.navigate", { url: `${BASE}/?e2e=stream#cosmos` });
  await waitFor(cdp, `Boolean(window.__cosmosEngineInfo && !document.getElementById("cosmos-stream-open").hidden && !document.getElementById("cosmos-download-mp4").hidden)`);
  await cdp.eval(`document.getElementById("cosmos-stream-open").click()`);
  await waitFor(cdp, `!document.getElementById("cosmos-cinema").hidden && document.getElementById("cosmos-video-player").getAttribute("src") === "/api/cosmos/midia/video"`);
  const playerState = await cdp.eval(`({
    cinemaOpen: !document.getElementById("cosmos-cinema").hidden,
    bodyLocked: document.body.classList.contains("cosmos-cinema-open"),
    videoSrc: document.getElementById("cosmos-video-player").getAttribute("src"),
    trackCount: document.querySelectorAll("#cosmos-video-player track").length,
    trackSrc: document.querySelector("#cosmos-video-player track")?.getAttribute("src"),
    trackDefault: document.querySelector("#cosmos-video-player track")?.default,
    downloadHref: document.getElementById("cosmos-cinema-download").getAttribute("href"),
  })`);
  assert.equal(playerState.cinemaOpen, true);
  assert.equal(playerState.bodyLocked, true);
  assert.equal(playerState.videoSrc, "/api/cosmos/midia/video");
  assert.equal(playerState.trackCount, 1);
  assert.equal(playerState.trackSrc, "/api/cosmos/legendas/poetica.vtt");
  assert.equal(playerState.trackDefault, true);
  assert.equal(playerState.downloadHref, "/api/cosmos/midia/video");

  // ESC fecha o player, pausa e libera o atributo src
  await cdp.eval(`window.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true }))`);
  await waitFor(cdp, `document.getElementById("cosmos-cinema").hidden === true`);
  const closedState = await cdp.eval(`({
    bodyLocked: document.body.classList.contains("cosmos-cinema-open"),
    hasSrc: document.getElementById("cosmos-video-player").hasAttribute("src"),
  })`);
  assert.equal(closedState.bodyLocked, false);
  assert.equal(closedState.hasSrc, false);

  // ----- Smoke modo determinístico ?cosmos_render=1 -----
  await cdp.send("Page.navigate", { url: `${BASE}/?cosmos_render=1&width=640&height=360` });
  await waitFor(cdp, `Boolean(window.__cosmosEngineReady)`);
  const info = await cdp.eval(`window.__cosmosEngineReady`);
  assert.equal(await cdp.eval(`window.__cosmosHeadless`), true);
  assert.equal(info.width, 640);
  assert.equal(info.height, 360);

  const chromeHidden = await cdp.eval(`({
    topbarDisplay: getComputedStyle(document.querySelector(".topbar")).display,
    overlayDisplay: getComputedStyle(document.getElementById("cosmos-overlay")).display,
    controlsDisplay: getComputedStyle(document.querySelector(".cosmos-controls-card")).display,
    refsDisplay: getComputedStyle(document.getElementById("cosmos-refs")).display,
  })`);
  assert.equal(chromeHidden.topbarDisplay, "none");
  assert.equal(chromeHidden.overlayDisplay, "none");
  assert.equal(chromeHidden.controlsDisplay, "none");
  assert.equal(chromeHidden.refsDisplay, "none");

  const renderedT = await cdp.eval(`window.__cosmosRenderFrame(95)`);
  assert.equal(renderedT, 95);

  // Verifica que o canvas renderizou pixels não-pretos em t=95s
  const brightness = await cdp.eval(`(() => {
    const c = document.getElementById("cosmos-canvas");
    const tmp = document.createElement("canvas");
    tmp.width = 64;
    tmp.height = 36;
    const ctx = tmp.getContext("2d");
    ctx.drawImage(c, 0, 0, 64, 36);
    const data = ctx.getImageData(0, 0, 64, 36).data;
    let sum = 0;
    for (let i = 0; i < data.length; i += 4) {
      sum += data[i] + data[i + 1] + data[i + 2];
    }
    return sum / (64 * 36 * 3);
  })()`);
  assert.ok(brightness > 1.0, `Frame em t=95s parece preto demais (brilho médio=${brightness})`);

  // Zero erros de console / exceções
  assert.deepEqual(cdp.errors, [], `Erros JS no Chromium: ${cdp.errors.join(" | ")}`);

  console.log(JSON.stringify({ ok: true, backend: info.backend, brightness: Number(brightness.toFixed(2)), errors: cdp.errors.length }));
} finally {
  if (cdp) cdp.close();
  chrome.kill("SIGKILL");
  try { fs.rmSync(userDataDir, { recursive: true, force: true }); } catch {}
}
"""
        env = dict(os.environ)
        env["COSMOS_TEST_BASE"] = self.base
        env["COSMOS_TEST_CHROME"] = self.chromium
        env["COSMOS_TEST_VIDEO_DIR"] = self._video_tmp.name
        proc = subprocess.run(
            ["node", "--input-type=module", "-e", node_script],
            cwd=RAIZ,
            env=env,
            capture_output=True,
            text=True,
            timeout=90,
        )
        self.assertEqual(proc.returncode, 0, f"stderr={proc.stderr}\nstdout={proc.stdout}")
        self.assertIn('"ok":true', proc.stdout)


if __name__ == "__main__":
    unittest.main()
