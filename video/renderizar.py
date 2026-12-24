#!/usr/bin/env python3
"""Renderizador determinístico WebGL2 → MP4 multi-faixa do EspiritAI (Cosmos 3D).

Usa exclusivamente Python 3 stdlib + Node.js v24 (WebSocket nativo para CDP)
+ Chromium headless local + FFmpeg em pipe único (`image2pipe`).

Saída MP4 (escrita atômica `<saida>.part.mp4` → `os.replace`):
- Vídeo: H.264 (`libx264`, `yuv420p`, `+faststart`), limpo sem texto queimado
- Áudio 0 (`default`): Trilha Orquestral + Narracao pt-BR (Padrao) — AAC 192 kbps
- Áudio 1 (`default=0`): Trilha Orquestral Espacial — AAC 192 kbps
- Legenda 0 (`mov_text`, `default=0`): Portugues - Contemplativo (Poetico)
- Legenda 1 (`mov_text`, `default=0`): Portugues - Estudo Nivel 1 (Kardec)
- Legenda 2 (`mov_text`, `default=0`): Portugues - Estudo Completo (Nivel 1 + 2 + Cosmologia)

Códigos de saída:
- 0: sucesso
- 1: erro de renderização / ffmpeg / backend WebGL2 indisponível
- 2: parâmetros CLI inválidos
- 3: Chromium headless não encontrado (`CHROMIUM_NAO_ENCONTRADO`)
"""

from __future__ import annotations

import argparse
import glob
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import wave
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from video import gerar_audio  # noqa: E402
from web import servidor as srv_mod  # noqa: E402

DB_PADRAO = RAIZ / "build" / "espiritai.db"
ROTEIRO_PADRAO = RAIZ / "video" / "roteiro_canone.json"
AUDIO_DIR_PADRAO = RAIZ / "build" / "video"


class ChromiumNaoEncontradoError(FileNotFoundError):
    """Lançada exclusivamente quando nenhum binário Chromium/Chrome headless é localizado."""

PRESETS: dict[str, dict[str, Any]] = {
    "preview": {
        "width": 1280,
        "height": 720,
        "fps": 30,
        "x264_preset": "veryfast",
        "crf": 21,
        "saida_padrao": "build/video/sinfonia_das_moradas_preview_720p30.mp4",
    },
    "master": {
        "width": 1920,
        "height": 1080,
        "fps": 60,
        "x264_preset": "medium",
        "crf": 18,
        "saida_padrao": "build/video/sinfonia_das_moradas_1080p60.mp4",
    },
}

INCLUIR_TRILHA_NARRADA = True
FAIXAS_AUDIO_META = (
    [
        {"indice": 0, "titulo": "Trilha Orquestral + Narracao pt-BR (Padrao)", "padrao": True},
        {"indice": 1, "titulo": "Trilha Orquestral Espacial", "padrao": False},
    ]
    if INCLUIR_TRILHA_NARRADA
    else [
        {"indice": 0, "titulo": "Trilha Orquestral Espacial (Padrao)", "padrao": True},
    ]
)

FAIXAS_LEGENDA_META = [
    {"indice": 0, "titulo": "Portugues - Contemplativo (Poetico)"},
    {"indice": 1, "titulo": "Portugues - Estudo Nivel 1 (Kardec)"},
    {"indice": 2, "titulo": "Portugues - Estudo Completo (Nivel 1 + 2 + Cosmologia)"},
]

ARQUIVOS_AUDIO_NECESSARIOS = (
    "trilha_orquestral.wav",
    "legendas_poetica.srt",
    "legendas_n1.srt",
    "legendas_completa.srt",
) + (("trilha_narrada.wav",) if INCLUIR_TRILHA_NARRADA else ())

# Script Node.js v24 (zero dependências npm, usa WebSocket nativo global).
# Captura quadros JPEG binários e envia direto ao stdout (pipe para ffmpeg).
# Progresso estruturado e metadados (__COSMOS_META__) vão para stderr.
NODE_CDP_RENDER_SCRIPT = r"""
import { spawn } from "node:child_process";
import { once } from "node:events";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const CHROME = process.env.COSMOS_RENDER_CHROME;
const URL_ALVO = process.env.COSMOS_RENDER_URL;
const WIDTH = Number(process.env.COSMOS_RENDER_WIDTH);
const HEIGHT = Number(process.env.COSMOS_RENDER_HEIGHT);
const FPS = Number(process.env.COSMOS_RENDER_FPS);
const INICIO = Number(process.env.COSMOS_RENDER_INICIO);
const TOTAL_FRAMES = Number(process.env.COSMOS_RENDER_FRAMES);
const JPEG_QUALITY = Number(process.env.COSMOS_RENDER_QUALITY || "94");
const CAPTURE_MODE = process.env.COSMOS_RENDER_CAPTURE || "todataurl";
const GL_BACKEND_MODE = process.env.COSMOS_RENDER_GL || "auto";

const LOG = (msg) => process.stderr.write(`${msg}\n`);
const META = (obj) => process.stderr.write(`__COSMOS_META__${JSON.stringify(obj)}\n`);

function fmtEta(seconds) {
  if (!Number.isFinite(seconds) || seconds < 0) return "--";
  const s = Math.round(seconds);
  const m = Math.floor(s / 60);
  const r = s % 60;
  return m > 0 ? `${m}m${String(r).padStart(2, "0")}s` : `${r}s`;
}

function hasDriRenderNode() {
  try {
    return fs.readdirSync("/dev/dri").some((f) => f.startsWith("renderD"));
  } catch {
    return false;
  }
}

function buildChromeArgs(userDataDir, glMode) {
  const base = [
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu-sandbox",
    "--ignore-gpu-blocklist",
    "--remote-debugging-port=0",
    `--user-data-dir=${userDataDir}`,
    `--window-size=${WIDTH},${HEIGHT}`,
  ];
  if (glMode === "egl") {
    return ["--headless=new", ...base, "--use-gl=angle", "--use-angle=gl-egl", "--enable-unsafe-swiftshader", "about:blank"];
  }
  return ["--headless", ...base, "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "about:blank"];
}

function getGlCandidates() {
  if (GL_BACKEND_MODE === "swiftshader") return ["swiftshader"];
  if (GL_BACKEND_MODE === "egl") return ["egl"];
  return hasDriRenderNode() ? ["egl", "swiftshader"] : ["swiftshader"];
}

async function launchChromium(userDataDir, glMode) {
  const chromeArgs = buildChromeArgs(userDataDir, glMode);
  const proc = spawn(CHROME, chromeArgs, { stdio: ["ignore", "ignore", "pipe"] });
  let chromeStderrTail = "";
  const devToolsUrl = await new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      try { proc.kill("SIGKILL"); } catch {}
      reject(new Error(`Timeout aguardando DevTools WebSocket (${glMode}).`));
    }, 20000);
    proc.stderr.on("data", (chunk) => {
      const txt = chunk.toString();
      chromeStderrTail = (chromeStderrTail + txt).slice(-2000);
      const m = txt.match(/DevTools listening on (ws:\/\/[^\s]+)/);
      if (m) {
        clearTimeout(timer);
        resolve(m[1]);
      }
    });
    proc.once("exit", (code) => {
      clearTimeout(timer);
      reject(new Error(`Chromium (${glMode}) encerrou prematuramente (código ${code}): ${chromeStderrTail.trim()}`));
    });
  });
  return { proc, devToolsUrl };
}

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
        const d = msg.params?.exceptionDetails;
        this.errors.push(`exception: ${d?.text || "unknown"} ${d?.exception?.description || ""}`);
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
      this.ws.addEventListener("error", (err) => reject(err?.error || new Error("Erro WebSocket CDP")), { once: true });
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
    try { this.ws.close(); } catch {}
  }
}

async function waitFor(cdp, expr, timeoutMs = 30000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    const ok = await cdp.eval(expr);
    if (ok) return ok;
    await new Promise((r) => setTimeout(r, 80));
  }
  throw new Error(`Timeout aguardando condição: ${expr}`);
}

let chrome = null;
let userDataDir = null;
let cdp = null;
let exitCode = 0;

// Evita stack trace feio caso ffmpeg feche o pipe cedo
process.stdout.on("error", (err) => {
  if (err && err.code === "EPIPE") {
    exitCode = 1;
    LOG("[render] Pipe fechado pelo ffmpeg (EPIPE).");
  }
});

try {
  let info = null;
  let isHeadless = false;
  let glCaps = null;
  let glModeUsed = null;
  let lastLaunchErr = null;

  for (const glMode of getGlCandidates()) {
    if (cdp) { cdp.close(); cdp = null; }
    if (chrome) { try { chrome.kill("SIGKILL"); } catch {} chrome = null; }
    if (userDataDir) { try { fs.rmSync(userDataDir, { recursive: true, force: true }); } catch {} userDataDir = null; }

    userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), "espiritai-render-"));
    try {
      const launched = await launchChromium(userDataDir, glMode);
      chrome = launched.proc;
      const devToolsUrl = launched.devToolsUrl;

      const portMatch = devToolsUrl.match(/:(\d+)\//);
      if (!portMatch) throw new Error(`URL DevTools inválida: ${devToolsUrl}`);
      const targetsResp = await fetch(`http://127.0.0.1:${portMatch[1]}/json/list`);
      const targets = await targetsResp.json();
      const pageTarget = targets.find((t) => t.type === "page");
      if (!pageTarget?.webSocketDebuggerUrl) {
        throw new Error("Alvo de página CDP não encontrado.");
      }

      cdp = new CDPClient(pageTarget.webSocketDebuggerUrl);
      await cdp.open();
      await cdp.send("Page.enable");
      await cdp.send("Runtime.enable");
      await cdp.send("Emulation.setDeviceMetricsOverride", {
        width: WIDTH,
        height: HEIGHT,
        deviceScaleFactor: 1,
        mobile: false,
      });

      await cdp.send("Page.navigate", { url: URL_ALVO });
      await waitFor(cdp, `Boolean(window.__cosmosEngineReady)`, 30000);
      info = await cdp.eval(`window.__cosmosEngineReady`);
      isHeadless = await cdp.eval(`window.__cosmosHeadless === true`);

      if (!isHeadless) {
        throw new Error("Modo headless (?cosmos_render=1) não foi ativado (window.__cosmosHeadless !== true).");
      }
      if (!info || info.backend !== "webgl2") {
        throw new Error(`Backend '${info?.backend}' não é webgl2 no modo ${glMode}.`);
      }
      glCaps = await cdp.eval(`(() => {
        const gl = window.__cosmosEngine?.gl;
        if (!gl) return { hasGl: false };
        const dbg = gl.getExtension("WEBGL_debug_renderer_info");
        return {
          hasGl: true,
          extColorBufferFloat: Boolean(gl.getExtension("EXT_color_buffer_float")),
          renderer: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER),
          version: gl.getParameter(gl.VERSION),
          useFloat: Boolean(window.__cosmosEngine?.gpu?.useFloat),
        };
      })()`);
      if (!glCaps?.hasGl) {
        throw new Error(`Contexto WebGL2 ausente no modo ${glMode}.`);
      }
      glModeUsed = glMode;
      break;
    } catch (err) {
      lastLaunchErr = err;
      LOG(`[render] Aviso: tentativa GL '${glMode}' falhou (${err?.message || err}).`);
    }
  }

  if (!glModeUsed || !info || info.backend !== "webgl2") {
    throw new Error(
      `Backend gráfico obrigatório 'webgl2' indisponível: ${lastLaunchErr?.message || JSON.stringify(info)}. ` +
      "Verifique flags EGL/SwiftShader do Chromium."
    );
  }
  if (info.width !== WIDTH || info.height !== HEIGHT) {
    throw new Error(`Resolução inesperada do engine: esperado ${WIDTH}x${HEIGHT}, obtido ${info.width}x${info.height}.`);
  }

  LOG(
    `[render] Chromium pronto: glMode=${glModeUsed} backend=${info.backend} ${info.width}x${info.height} ` +
    `extFloat=${glCaps.extColorBufferFloat} useFloat=${glCaps.useFloat} renderer="${glCaps.renderer}"`
  );
  META({
    event: "ready",
    glMode: glModeUsed,
    headless: isHeadless,
    info,
    glCaps,
    captureMode: CAPTURE_MODE,
  });

  const startMs = Date.now();
  let lastLogMs = startMs;
  const qFloat = (Math.max(10, Math.min(100, JPEG_QUALITY)) / 100.0).toFixed(2);
  const prefix = "data:image/jpeg;base64,";

  for (let i = 0; i < TOTAL_FRAMES; i++) {
    const t = INICIO + i / FPS;
    let buf;
    if (CAPTURE_MODE === "screenshot") {
      await cdp.eval(`window.__cosmosRenderFrame(${t})`);
      const shot = await cdp.send("Page.captureScreenshot", {
        format: "jpeg",
        quality: JPEG_QUALITY,
        optimizeForSpeed: true,
        fromSurface: true,
      });
      buf = Buffer.from(shot.data, "base64");
    } else {
      const dataUrl = await cdp.eval(
        `(() => { window.__cosmosRenderFrame(${t}); return document.getElementById("cosmos-canvas").toDataURL("image/jpeg", ${qFloat}); })()`
      );
      if (typeof dataUrl !== "string" || !dataUrl.startsWith(prefix)) {
        throw new Error(`Frame ${i} (t=${t.toFixed(3)}s) retornou dataURL inválido.`);
      }
      buf = Buffer.from(dataUrl.slice(prefix.length), "base64");
    }

    if (!buf || buf.length < 100) {
      throw new Error(`Frame ${i} (t=${t.toFixed(3)}s) gerou buffer JPEG vazio/inválido.`);
    }

    if (!process.stdout.write(buf)) {
      await once(process.stdout, "drain");
    }

    const nowMs = Date.now();
    const done = i + 1;
    if (done === 1 || done === TOTAL_FRAMES || (nowMs - lastLogMs) >= 1500) {
      const elapsedS = Math.max(0.001, (nowMs - startMs) / 1000);
      const effFps = done / elapsedS;
      const msPerFrame = (elapsedS * 1000) / done;
      const pct = (done / TOTAL_FRAMES) * 100;
      const etaS = (TOTAL_FRAMES - done) / Math.max(1e-6, effFps);
      LOG(
        `[render] quadro ${done}/${TOTAL_FRAMES} (${pct.toFixed(1)}%) | ` +
        `t=${t.toFixed(2)}s | ${msPerFrame.toFixed(1)} ms/frame (${effFps.toFixed(2)} fps) | ETA ${fmtEta(etaS)}`
      );
      lastLogMs = nowMs;
    }
  }

  const totalElapsedS = Math.max(0.001, (Date.now() - startMs) / 1000);
  const avgFps = TOTAL_FRAMES / totalElapsedS;
  const avgMs = (totalElapsedS * 1000) / TOTAL_FRAMES;

  if (cdp.errors.length > 0) {
    LOG(`[render] AVISO console/exceções JS (${cdp.errors.length}): ${cdp.errors.slice(0, 5).join(" | ")}`);
  }

  META({
    event: "done",
    quadros: TOTAL_FRAMES,
    tempo_render_segundos: Number(totalElapsedS.toFixed(3)),
    ms_por_quadro: Number(avgMs.toFixed(2)),
    fps_efetivo: Number(avgFps.toFixed(3)),
    js_errors: cdp.errors.length,
  });
} catch (err) {
  exitCode = 1;
  LOG(`[render] ERRO CDP: ${err?.stack || err?.message || err}`);
} finally {
  if (cdp) cdp.close();
  if (chrome) { try { chrome.kill("SIGKILL"); } catch {} }
  if (userDataDir) { try { fs.rmSync(userDataDir, { recursive: true, force: true }); } catch {} }
}

process.exit(exitCode);
"""


def descobrir_chromium() -> tuple[str | None, str | None]:
    """Localiza o binário Chromium/Chrome headless.

    Retorna `(caminho, None)` em sucesso ou `(None, mensagem_erro)` em falha.
    Se `ESPIRITAI_CHROMIUM_BIN` estiver definida, valida estritamente sem fallback.
    """
    env_bin = os.environ.get("ESPIRITAI_CHROMIUM_BIN")
    if env_bin is not None and env_bin.strip() != "":
        caminho = Path(env_bin.strip())
        if caminho.is_file() and os.access(caminho, os.X_OK):
            return str(caminho), None
        return (
            None,
            f"ESPIRITAI_CHROMIUM_BIN aponta para um executável inexistente ou não executável: {env_bin}",
        )

    padrao = str(Path.home() / ".cache" / "ms-playwright" / "chromium-*" / "chrome-linux*" / "chrome")
    encontrados = glob.glob(padrao)

    def _chave_revisao(p: str) -> tuple[int, str]:
        m = re.search(r"chromium-(\d+)", p)
        return (int(m.group(1)) if m else 0, p)

    for cand in sorted(encontrados, key=_chave_revisao, reverse=True):
        cpath = Path(cand)
        if cpath.is_file() and os.access(cpath, os.X_OK):
            return str(cpath), None

    for nome in ("chromium", "chromium-browser", "google-chrome"):
        achado = shutil.which(nome)
        if achado:
            return achado, None

    return (
        None,
        "Nenhum binário Chromium/Chrome headless encontrado. Defina ESPIRITAI_CHROMIUM_BIN apontando para o executável.",
    )


def _duracao_wav(caminho: Path) -> float:
    with wave.open(str(caminho), "rb") as wf:
        sr = wf.getframerate()
        if sr <= 0:
            return 0.0
        return wf.getnframes() / float(sr)


_SRT_TIME_RE = re.compile(
    r"(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2}),(\d{3})"
)


def _parse_srt_ms(h: str, m: str, s: str, ms: str) -> int:
    return ((int(h) * 60 + int(m)) * 60 + int(s)) * 1000 + int(ms)


def _formatar_srt_ms(ms_total: int) -> str:
    ms_total = max(0, int(ms_total))
    horas = ms_total // 3_600_000
    resto = ms_total % 3_600_000
    minutos = resto // 60_000
    resto = resto % 60_000
    segs = resto // 1000
    ms = resto % 1000
    return f"{horas:02d}:{minutos:02d}:{segs:02d},{ms:03d}"


def recortar_srt(src: Path, dst: Path, inicio_s: float, duracao_s: float) -> Path:
    """Recorta e desloca cues de um `.srt` para o intervalo `[inicio_s, inicio_s + duracao_s]`."""
    ini_ms = int(round(inicio_s * 1000.0))
    fim_ms = int(round((inicio_s + duracao_s) * 1000.0))
    conteudo = src.read_text(encoding="utf-8")
    blocos_raw = re.split(r"\r?\n\s*\r?\n", conteudo.strip())

    saidas: list[str] = []
    idx_out = 1
    for blk in blocos_raw:
        linhas = [ln for ln in blk.splitlines() if ln.strip() != ""]
        if len(linhas) < 2:
            continue
        match = None
        linha_tempo_idx = -1
        for i, ln in enumerate(linhas[:3]):
            m = _SRT_TIME_RE.search(ln)
            if m:
                match = m
                linha_tempo_idx = i
                break
        if not match:
            continue
        c_ini = _parse_srt_ms(*match.groups()[:4])
        c_fim = _parse_srt_ms(*match.groups()[4:])
        ov_ini = max(c_ini, ini_ms)
        ov_fim = min(c_fim, fim_ms)
        if ov_fim <= ov_ini:
            continue
        texto = "\n".join(linhas[linha_tempo_idx + 1 :]).strip()
        if not texto:
            continue
        saidas.append(
            f"{idx_out}\n{_formatar_srt_ms(ov_ini - ini_ms)} --> {_formatar_srt_ms(ov_fim - ini_ms)}\n{texto}\n"
        )
        idx_out += 1

    if not saidas:
        saidas.append(f"1\n00:00:00,000 --> {_formatar_srt_ms(fim_ms - ini_ms)}\n...\n")

    dst.write_text("\n".join(saidas), encoding="utf-8")
    return dst


def preparar_insumos_audio_e_legendas(
    audio_dir: Path,
    tmp_dir: Path,
    roteiro: dict[str, Any],
    inicio_s: float,
    duracao_s: float,
) -> tuple[dict[str, Path], float]:
    """Localiza e reutiliza WAV/SRT existentes ou gera em `tmp_dir`.

    Retorna `(caminhos, offset_audio_s)` onde `offset_audio_s` é o `-ss` a aplicar
    nos inputs `.wav` (já 0.0 se gerado especificamente ou igual a `inicio_s` se reutilizado).
    """
    duracao_roteiro = float(roteiro["duracao_segundos"])
    necessario = inicio_s + duracao_s
    todos_existem = all((audio_dir / nome).is_file() for nome in ARQUIVOS_AUDIO_NECESSARIOS)

    reutilizar = False
    wav_dur = 0.0
    if todos_existem:
        try:
            d_orq = _duracao_wav(audio_dir / "trilha_orquestral.wav")
            wav_dur = d_orq
            if INCLUIR_TRILHA_NARRADA:
                d_nar = _duracao_wav(audio_dir / "trilha_narrada.wav")
                wav_dur = min(d_orq, d_nar)
            if wav_dur + 0.05 >= necessario:
                reutilizar = True
        except Exception:
            reutilizar = False

    if reutilizar:
        orq_wav = audio_dir / "trilha_orquestral.wav"
        precisa_recortar_srt = (inicio_s > 0.001) or (duracao_s < wav_dur - 0.1)
        if precisa_recortar_srt:
            srt_poet = recortar_srt(audio_dir / "legendas_poetica.srt", tmp_dir / "legendas_poetica.srt", inicio_s, duracao_s)
            srt_n1 = recortar_srt(audio_dir / "legendas_n1.srt", tmp_dir / "legendas_n1.srt", inicio_s, duracao_s)
            srt_comp = recortar_srt(audio_dir / "legendas_completa.srt", tmp_dir / "legendas_completa.srt", inicio_s, duracao_s)
        else:
            srt_poet = audio_dir / "legendas_poetica.srt"
            srt_n1 = audio_dir / "legendas_n1.srt"
            srt_comp = audio_dir / "legendas_completa.srt"
        insumos = {
            "trilha_orquestral_wav": orq_wav,
            "legendas_poetica_srt": srt_poet,
            "legendas_n1_srt": srt_n1,
            "legendas_completa_srt": srt_comp,
        }
        if INCLUIR_TRILHA_NARRADA:
            insumos["trilha_narrada_wav"] = audio_dir / "trilha_narrada.wav"
        return (insumos, inicio_s)

    # Gera artefatos completos em diretório temporário (suporta mesmo trechos < 5s)
    dur_gerar = max(5.0, necessario)
    if dur_gerar >= duracao_roteiro - 0.05:
        dur_gerar = duracao_roteiro

    orq_wav = tmp_dir / "trilha_orquestral.wav"
    cues_json = tmp_dir / "narracao_cues.json"

    esq, dir_ = gerar_audio.sintetizar_buffers_orquestrais(duracao_segundos=dur_gerar, sample_rate=gerar_audio.SAMPLE_RATE)
    gerar_audio._escrever_wav_atomico(orq_wav, esq, dir_, sample_rate=gerar_audio.SAMPLE_RATE)
    if INCLUIR_TRILHA_NARRADA:
        nar_wav = tmp_dir / "trilha_narrada.wav"
        gerar_audio.sintetizar_trilha_narrada(
            roteiro=roteiro,
            orquestral_esq=esq,
            orquestral_dir=dir_,
            caminho_wav=nar_wav,
            caminho_cues=cues_json,
            duracao_segundos=dur_gerar,
            sample_rate=gerar_audio.SAMPLE_RATE,
        )
    srts_full = gerar_audio.exportar_legendas_srt(roteiro, tmp_dir, duracao_segundos=dur_gerar)

    if inicio_s > 0.001 or duracao_s < dur_gerar - 0.05:
        srt_poet = recortar_srt(srts_full["legendas_poetica_srt"], tmp_dir / "legendas_poetica_cut.srt", inicio_s, duracao_s)
        srt_n1 = recortar_srt(srts_full["legendas_n1_srt"], tmp_dir / "legendas_n1_cut.srt", inicio_s, duracao_s)
        srt_comp = recortar_srt(srts_full["legendas_completa_srt"], tmp_dir / "legendas_completa_cut.srt", inicio_s, duracao_s)
    else:
        srt_poet = srts_full["legendas_poetica_srt"]
        srt_n1 = srts_full["legendas_n1_srt"]
        srt_comp = srts_full["legendas_completa_srt"]

    insumos = {
        "trilha_orquestral_wav": orq_wav,
        "legendas_poetica_srt": srt_poet,
        "legendas_n1_srt": srt_n1,
        "legendas_completa_srt": srt_comp,
    }
    if INCLUIR_TRILHA_NARRADA:
        insumos["trilha_narrada_wav"] = nar_wav
    return (insumos, inicio_s)


def montar_comando_ffmpeg(
    ffmpeg_bin: str,
    part_path: Path,
    insumos: dict[str, Path],
    *,
    fps: int,
    total_frames: int,
    offset_audio_s: float,
    duracao_s: float,
    x264_preset: str,
    crf: int,
) -> list[str]:
    """Constrói o comando FFmpeg de muxing em passada única (2 áudios + 3 legendas; narração como default)."""
    cmd = [
        ffmpeg_bin,
        "-y",
        "-v",
        "error",
        "-f",
        "image2pipe",
        "-c:v",
        "mjpeg",
        "-framerate",
        str(fps),
        "-i",
        "pipe:0",
    ]
    chaves_wav = ["trilha_narrada_wav", "trilha_orquestral_wav"] if INCLUIR_TRILHA_NARRADA else ["trilha_orquestral_wav"]
    for chave_wav in chaves_wav:
        if offset_audio_s > 0.0:
            cmd.extend(["-ss", f"{offset_audio_s:.6f}"])
        cmd.extend(["-t", f"{duracao_s:.6f}", "-i", str(insumos[chave_wav])])

    chaves_srt = ("legendas_poetica_srt", "legendas_n1_srt", "legendas_completa_srt")
    for chave_srt in chaves_srt:
        cmd.extend(["-i", str(insumos[chave_srt])])

    idx_primeira_legenda = 1 + len(chaves_wav)

    cmd.extend([
        "-map", "0:v:0",
        "-map", "1:a:0",
    ])
    if INCLUIR_TRILHA_NARRADA:
        cmd.append("-map")
        cmd.append(f"{idx_primeira_legenda - 1}:a:0")
    for i in range(len(chaves_srt)):
        cmd.extend(["-map", f"{idx_primeira_legenda + i}:s:0"])

    cmd.extend([
        "-c:v", "libx264",
        "-preset", x264_preset,
        "-crf", str(crf),
        "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-pix_fmt", "yuv420p",
        "-r", str(fps),
        "-frames:v", str(total_frames),
        "-c:a", "aac",
        "-b:a", "192k",
        "-c:s", "mov_text",
        "-disposition:a:0", "default",
    ])
    if INCLUIR_TRILHA_NARRADA:
        cmd.extend(["-disposition:a:1", "0"])
    cmd.extend([
        "-disposition:s:0", "0",
        "-disposition:s:1", "0",
        "-disposition:s:2", "0",
    ])
    if INCLUIR_TRILHA_NARRADA:
        cmd.extend([
            "-metadata:s:a:0", "language=por",
            "-metadata:s:a:0", "title=Trilha Orquestral + Narracao pt-BR (Padrao)",
            "-metadata:s:a:0", "handler_name=Trilha Orquestral + Narracao pt-BR (Padrao)",
            "-metadata:s:a:1", "language=por",
            "-metadata:s:a:1", "title=Trilha Orquestral Espacial",
            "-metadata:s:a:1", "handler_name=Trilha Orquestral Espacial",
        ])
    else:
        cmd.extend([
            "-metadata:s:a:0", "language=por",
            "-metadata:s:a:0", "title=Trilha Orquestral Espacial (Padrao)",
            "-metadata:s:a:0", "handler_name=Trilha Orquestral Espacial (Padrao)",
        ])
    cmd.extend([
        "-metadata:s:s:0", "language=por",
        "-metadata:s:s:0", "title=Portugues - Contemplativo (Poetico)",
        "-metadata:s:s:0", "handler_name=Portugues - Contemplativo (Poetico)",
        "-metadata:s:s:1", "language=por",
        "-metadata:s:s:1", "title=Portugues - Estudo Nivel 1 (Kardec)",
        "-metadata:s:s:1", "handler_name=Portugues - Estudo Nivel 1 (Kardec)",
        "-metadata:s:s:2", "language=por",
        "-metadata:s:s:2", "title=Portugues - Estudo Completo (Nivel 1 + 2 + Cosmologia)",
        "-metadata:s:s:2", "handler_name=Portugues - Estudo Completo (Nivel 1 + 2 + Cosmologia)",
        "-movflags", "+faststart+use_metadata_tags",
        str(part_path),
    ])
    return cmd


def _iter_boxes(fh: Any, start: int, end: int) -> list[tuple[bytes, int, int, int]]:
    """Retorna lista de (box_type, box_start, payload_start, box_end) dentro de [start, end)."""
    boxes: list[tuple[bytes, int, int, int]] = []
    pos = start
    while pos + 8 <= end:
        fh.seek(pos)
        header = fh.read(8)
        if len(header) < 8:
            break
        size = int.from_bytes(header[:4], "big")
        btype = header[4:8]
        hdr_len = 8
        if size == 1:
            ext = fh.read(8)
            if len(ext) < 8:
                break
            size = int.from_bytes(ext, "big")
            hdr_len = 16
        elif size == 0:
            size = end - pos
        if size < hdr_len or pos + size > end:
            break
        boxes.append((btype, pos, pos + hdr_len, pos + size))
        pos += size
    return boxes


def _desativar_default_legendas_mp4(mp4_path: Path) -> int:
    """Limpa o bit `track_enabled` (0x01) do `tkhd` das trilhas de legenda (`sbtl`/`text`).

    Necessário porque o muxer MP4 do FFmpeg (movenc) força `MOV_TRACK_ENABLED` na primeira
    trilha `mov_text` mesmo quando `-disposition:s:0 0` é passado. Altera apenas 1 byte por
    trilha de legenda in-place (preservando `0x02` `in_movie`), sem reencodar nem realocar.
    """
    atualizadas = 0
    file_size = mp4_path.stat().st_size
    with open(mp4_path, "r+b") as fh:
        top = _iter_boxes(fh, 0, file_size)
        for btype, _, moov_pay, moov_end in top:
            if btype != b"moov":
                continue
            for ttype, _, trak_pay, trak_end in _iter_boxes(fh, moov_pay, moov_end):
                if ttype != b"trak":
                    continue
                tkhd_flags_pos: int | None = None
                tkhd_flags_val = 0
                handler_type: bytes | None = None
                for ctype, _, cpay, cend in _iter_boxes(fh, trak_pay, trak_end):
                    if ctype == b"tkhd" and cpay + 4 <= cend:
                        fh.seek(cpay)
                        raw_vf = fh.read(4)
                        if len(raw_vf) == 4:
                            tkhd_flags_pos = cpay + 1
                            tkhd_flags_val = int.from_bytes(raw_vf[1:4], "big")
                    elif ctype == b"mdia":
                        for mtype, _, mpay, mend in _iter_boxes(fh, cpay, cend):
                            if mtype == b"hdlr" and mpay + 12 <= mend:
                                fh.seek(mpay + 8)
                                handler_type = fh.read(4)
                if handler_type in (b"sbtl", b"text") and tkhd_flags_pos is not None:
                    novo = tkhd_flags_val & ~0x01
                    if novo != tkhd_flags_val:
                        fh.seek(tkhd_flags_pos)
                        fh.write(novo.to_bytes(3, "big"))
                        atualizadas += 1
    return atualizadas


def _caminho_part(saida: Path) -> Path:
    return saida.with_name(f"{saida.stem}.part.mp4")


def _validar_saida_ffprobe(mp4_path: Path, expected_frames: int) -> None:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return
    proc = subprocess.run(
        [ffprobe, "-v", "error", "-show_streams", "-of", "json", str(mp4_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe falhou ao validar {mp4_path.name}: {proc.stderr.strip()}")
    data = json.loads(proc.stdout)
    streams = data.get("streams") or []
    videos = [s for s in streams if s.get("codec_type") == "video"]
    audios = [s for s in streams if s.get("codec_type") == "audio"]
    subs = [s for s in streams if s.get("codec_type") == "subtitle"]
    audios_esperados = 2 if INCLUIR_TRILHA_NARRADA else 1
    if len(videos) != 1 or len(audios) != audios_esperados or len(subs) != 3:
        raise RuntimeError(
            f"Contagem inesperada de streams em {mp4_path.name}: "
            f"video={len(videos)} audio={len(audios)} (esperado {audios_esperados}) subtitle={len(subs)}"
        )
    nb_frames_raw = videos[0].get("nb_frames")
    if nb_frames_raw is not None:
        nb_frames = int(nb_frames_raw)
        if nb_frames != expected_frames:
            raise RuntimeError(
                f"Contagem de quadros divergente em {mp4_path.name}: esperado {expected_frames}, obtido {nb_frames}"
            )


def _executar_pipeline_cdp_ffmpeg(
    *,
    chromium_bin: str,
    node_bin: str,
    url_render: str,
    ffmpeg_cmd: list[str],
    width: int,
    height: int,
    fps: int,
    inicio_s: float,
    total_frames: int,
    jpeg_quality: int = 94,
    capture_mode: str = "todataurl",
    gl_mode: str = "auto",
) -> dict[str, Any]:
    """Executa Node CDP → pipe direto → FFmpeg e retorna metadados de renderização."""
    env = dict(os.environ)
    env["COSMOS_RENDER_CHROME"] = chromium_bin
    env["COSMOS_RENDER_URL"] = url_render
    env["COSMOS_RENDER_WIDTH"] = str(width)
    env["COSMOS_RENDER_HEIGHT"] = str(height)
    env["COSMOS_RENDER_FPS"] = str(fps)
    env["COSMOS_RENDER_INICIO"] = f"{inicio_s:.6f}"
    env["COSMOS_RENDER_FRAMES"] = str(total_frames)
    env["COSMOS_RENDER_QUALITY"] = str(jpeg_quality)
    env["COSMOS_RENDER_CAPTURE"] = capture_mode
    env["COSMOS_RENDER_GL"] = gl_mode

    node_proc = subprocess.Popen(
        [node_bin, "--input-type=module", "-e", NODE_CDP_RENDER_SCRIPT],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        bufsize=0,
    )
    assert node_proc.stdout is not None
    assert node_proc.stderr is not None

    meta: dict[str, Any] = {}
    node_errors: list[str] = []

    def _ler_node_stderr() -> None:
        assert node_proc.stderr is not None
        for raw_line in iter(node_proc.stderr.readline, b""):
            line = raw_line.decode("utf-8", errors="replace").rstrip("\n")
            if line.startswith("__COSMOS_META__"):
                try:
                    ev = json.loads(line[len("__COSMOS_META__") :])
                    if ev.get("event") == "ready":
                        meta["ready"] = ev
                    elif ev.get("event") == "done":
                        meta["done"] = ev
                except json.JSONDecodeError:
                    pass
                continue
            print(line, file=sys.stderr, flush=True)
            if "ERRO" in line:
                node_errors.append(line)

    stderr_thread = threading.Thread(target=_ler_node_stderr, daemon=True)
    stderr_thread.start()

    ffmpeg_proc = subprocess.Popen(
        ffmpeg_cmd,
        stdin=node_proc.stdout,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    # Fecha a cópia local do fd de leitura para que ffmpeg receba EOF real quando Node encerrar.
    node_proc.stdout.close()

    try:
        ffmpeg_stderr_bytes = ffmpeg_proc.stderr.read() if ffmpeg_proc.stderr else b""
        if ffmpeg_proc.stderr:
            ffmpeg_proc.stderr.close()
        ffmpeg_rc = ffmpeg_proc.wait()
        node_rc = node_proc.wait()
        stderr_thread.join(timeout=5)
        if node_proc.stderr:
            node_proc.stderr.close()
    except BaseException:
        for proc in (node_proc, ffmpeg_proc):
            if proc.poll() is None:
                proc.terminate()
        for proc in (node_proc, ffmpeg_proc):
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
        if ffmpeg_proc.stderr:
            ffmpeg_proc.stderr.close()
        if node_proc.stderr:
            node_proc.stderr.close()
        raise

    ffmpeg_stderr = ffmpeg_stderr_bytes.decode("utf-8", errors="replace").strip()

    if node_rc != 0:
        detalhe = "; ".join(node_errors[-3:]) if node_errors else f"código {node_rc}"
        if ffmpeg_rc != 0:
            ff_det = f" | ffmpeg código {ffmpeg_rc}: {ffmpeg_stderr or 'sem detalhes'}"
            raise RuntimeError(f"Captura Chromium/CDP falhou ({detalhe}){ff_det}")
        raise RuntimeError(f"Captura Chromium/CDP falhou: {detalhe}")
    if ffmpeg_rc != 0:
        raise RuntimeError(
            f"ffmpeg falhou com código {ffmpeg_rc}: {ffmpeg_stderr or 'sem detalhes'}"
        )

    return meta


def renderizar_video(
    *,
    preset: str = "master",
    duracao_s: float | None = None,
    inicio_s: float = 0.0,
    saida: Path | str | None = None,
    audio_dir: Path | str = AUDIO_DIR_PADRAO,
    roteiro_path: Path | str = ROTEIRO_PADRAO,
    chromium_bin: str | None = None,
    ffmpeg_bin: str | None = None,
    node_bin: str | None = None,
    jpeg_quality: int = 94,
    capture_mode: str = "todataurl",
    gl_mode: str = "auto",
    pipeline_fn: Any = None,
) -> dict[str, Any]:
    """Executa o render completo com escrita atômica em `<stem>.part.mp4` → `os.replace`."""
    if preset not in PRESETS:
        raise ValueError(f"Preset inválido: {preset}. Use 'preview' ou 'master'.")

    cfg = PRESETS[preset]
    roteiro = gerar_audio.carregar_roteiro(roteiro_path)
    duracao_roteiro = float(roteiro["duracao_segundos"])

    if not math.isfinite(inicio_s) or inicio_s < 0.0 or inicio_s >= duracao_roteiro:
        raise ValueError(f"--inicio deve estar entre 0 e {duracao_roteiro - 0.1:.1f} segundos.")

    duracao_efetiva = (duracao_roteiro - inicio_s) if duracao_s is None else float(duracao_s)
    if not math.isfinite(duracao_efetiva) or duracao_efetiva <= 0.0:
        raise ValueError("--duracao deve ser um número positivo.")
    if inicio_s + duracao_efetiva > duracao_roteiro + 1e-6:
        raise ValueError(
            f"Intervalo [{inicio_s:.2f}, {inicio_s + duracao_efetiva:.2f}] excede a duração do roteiro ({duracao_roteiro:.1f}s)."
        )

    width = int(cfg["width"])
    height = int(cfg["height"])
    fps = int(cfg["fps"])
    total_frames = max(1, int(round(duracao_efetiva * fps)))

    if chromium_bin is None:
        chromium_bin, erro_chrome = descobrir_chromium()
        if not chromium_bin:
            raise ChromiumNaoEncontradoError(erro_chrome or "Chromium não encontrado.")

    ffmpeg_exec = ffmpeg_bin or shutil.which("ffmpeg")
    if not ffmpeg_exec:
        raise RuntimeError("ffmpeg não encontrado no PATH.")

    node_exec = node_bin or shutil.which("node")
    if not node_exec:
        raise RuntimeError("node não encontrado no PATH.")

    saida_path = Path(saida) if saida else (RAIZ / cfg["saida_padrao"])
    saida_path.parent.mkdir(parents=True, exist_ok=True)
    part_path = _caminho_part(saida_path)
    if part_path.exists():
        part_path.unlink(missing_ok=True)

    audio_dir_path = Path(audio_dir)
    t0 = time.monotonic()

    srv = None
    srv_thread = None
    try:
        with tempfile.TemporaryDirectory(prefix="espiritai-render-media-") as tmp_str:
            tmp_dir = Path(tmp_str)
            insumos, offset_audio_s = preparar_insumos_audio_e_legendas(
                audio_dir=audio_dir_path,
                tmp_dir=tmp_dir,
                roteiro=roteiro,
                inicio_s=inicio_s,
                duracao_s=duracao_efetiva,
            )

            ffmpeg_cmd = montar_comando_ffmpeg(
                ffmpeg_exec,
                part_path,
                insumos,
                fps=fps,
                total_frames=total_frames,
                offset_audio_s=offset_audio_s,
                duracao_s=duracao_efetiva,
                x264_preset=cfg["x264_preset"],
                crf=cfg["crf"],
            )

            srv = srv_mod.criar_servidor(
                "127.0.0.1",
                0,
                DB_PADRAO,
                silencioso=True,
                roteiro_path=Path(roteiro_path),
                video_dir=audio_dir_path,
            )
            port = srv.server_address[1]
            srv_thread = threading.Thread(target=srv.serve_forever, daemon=True)
            srv_thread.start()

            url_render = f"http://127.0.0.1:{port}/?cosmos_render=1&width={width}&height={height}"
            print(
                f"[render] Preset: {preset} ({width}x{height} @ {fps} fps, "
                f"inicio={inicio_s:.1f}s, duracao={duracao_efetiva:.1f}s, {total_frames} quadros)",
                file=sys.stderr,
                flush=True,
            )

            runner = pipeline_fn or _executar_pipeline_cdp_ffmpeg
            meta = runner(
                chromium_bin=chromium_bin,
                node_bin=node_exec,
                url_render=url_render,
                ffmpeg_cmd=ffmpeg_cmd,
                width=width,
                height=height,
                fps=fps,
                inicio_s=inicio_s,
                total_frames=total_frames,
                jpeg_quality=jpeg_quality,
                capture_mode=capture_mode,
                gl_mode=gl_mode,
            )

            if not part_path.is_file() or part_path.stat().st_size == 0:
                raise RuntimeError(f"Arquivo temporário de render ausente ou vazio: {part_path}")

            _desativar_default_legendas_mp4(part_path)
            _validar_saida_ffprobe(part_path, total_frames)
            os.replace(part_path, saida_path)
    except BaseException:
        if part_path.exists():
            part_path.unlink(missing_ok=True)
        raise
    finally:
        if srv is not None:
            srv.shutdown()
            srv.server_close()
        if srv_thread is not None:
            srv_thread.join(timeout=5)

    elapsed_total = max(0.001, time.monotonic() - t0)
    ready_info = (meta or {}).get("ready") or {}
    done_info = (meta or {}).get("done") or {}
    backend = (ready_info.get("info") or {}).get("backend")
    gl_caps = ready_info.get("glCaps") or {}

    return {
        "ok": True,
        "preset": preset,
        "resolucao": f"{width}x{height}",
        "fps": fps,
        "inicio_segundos": float(inicio_s),
        "quadros_renderizados": total_frames,
        "duracao_segundos": float(duracao_efetiva),
        "arquivo_mp4": str(saida_path),
        "tamanho_bytes": saida_path.stat().st_size,
        "backend": backend or "desconhecido",
        "gl_mode": ready_info.get("glMode"),
        "gl_renderer": gl_caps.get("renderer"),
        "ext_color_buffer_float": gl_caps.get("extColorBufferFloat"),
        "tempo_render_segundos": done_info.get("tempo_render_segundos", round(elapsed_total, 3)),
        "tempo_total_segundos": round(elapsed_total, 3),
        "ms_por_quadro": done_info.get("ms_por_quadro", round((elapsed_total * 1000) / total_frames, 2)),
        "fps_efetivo": done_info.get("fps_efetivo", round(total_frames / elapsed_total, 3)),
        "faixas_audio": FAIXAS_AUDIO_META,
        "faixas_legenda": FAIXAS_LEGENDA_META,
    }


def _emitir_erro(msg: str, as_json: bool, codigo: str | None = None) -> None:
    if as_json:
        payload: dict[str, Any] = {"ok": False}
        if codigo:
            payload["codigo"] = codigo
        payload["erro"] = msg
        print(json.dumps(payload, ensure_ascii=False))
    else:
        prefixo = f"[{codigo}] " if codigo else ""
        print(f"[render] ERRO: {prefixo}{msg}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Renderiza deterministicamente o vídeo 3D Cosmos multi-faixa em MP4."
    )
    parser.add_argument(
        "--preset",
        choices=("master", "preview"),
        default="master",
        help="Preset de resolução/fps (padrão: master 1920x1080 @ 60 fps).",
    )
    parser.add_argument(
        "--duracao",
        type=float,
        default=None,
        help="Duração em segundos a renderizar (padrão: até o fim do roteiro).",
    )
    parser.add_argument(
        "--inicio",
        type=float,
        default=0.0,
        help="Instante inicial em segundos no roteiro (padrão: 0).",
    )
    parser.add_argument(
        "--saida",
        default=None,
        help="Caminho do arquivo .mp4 de saída.",
    )
    parser.add_argument(
        "--audio-dir",
        default=str(AUDIO_DIR_PADRAO),
        help="Diretório com os .wav e .srt pré-gerados (padrão: build/video).",
    )
    parser.add_argument(
        "--roteiro",
        default=str(ROTEIRO_PADRAO),
        help="Caminho para roteiro_canone.json.",
    )
    parser.add_argument(
        "--qualidade-jpeg",
        type=int,
        default=94,
        help="Qualidade JPEG do pipe intermediário (10..100, padrão: 94).",
    )
    parser.add_argument(
        "--captura",
        choices=("todataurl", "screenshot"),
        default="todataurl",
        help="Método de captura de quadro (padrão: todataurl).",
    )
    parser.add_argument(
        "--gl-backend",
        choices=("auto", "egl", "swiftshader"),
        default="auto",
        help="Backend ANGLE/WebGL2: auto tenta GPU EGL antes de SwiftShader (padrão: auto).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emite resultado estruturado JSON em stdout.",
    )
    args = parser.parse_args(argv)

    # Validação antecipada do Chromium antes de gerar áudio temporário
    chromium_bin, erro_chrome = descobrir_chromium()
    if not chromium_bin:
        _emitir_erro(
            erro_chrome or "Nenhum binário Chromium/Chrome headless encontrado.",
            args.json,
            codigo="CHROMIUM_NAO_ENCONTRADO",
        )
        return 3

    try:
        resultado = renderizar_video(
            preset=args.preset,
            duracao_s=args.duracao,
            inicio_s=args.inicio,
            saida=args.saida,
            audio_dir=args.audio_dir,
            roteiro_path=args.roteiro,
            chromium_bin=chromium_bin,
            jpeg_quality=args.qualidade_jpeg,
            capture_mode=args.captura,
            gl_mode=args.gl_backend,
        )
    except ValueError as exc:
        _emitir_erro(str(exc), args.json)
        return 2
    except ChromiumNaoEncontradoError as exc:
        _emitir_erro(str(exc), args.json, codigo="CHROMIUM_NAO_ENCONTRADO")
        return 3
    except FileNotFoundError as exc:
        _emitir_erro(str(exc), args.json)
        return 2
    except KeyboardInterrupt:
        _emitir_erro("Renderização interrompida pelo usuário.", args.json)
        return 130
    except Exception as exc:  # noqa: BLE001
        _emitir_erro(str(exc), args.json)
        return 1

    if args.json:
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    else:
        print(
            f"[render] Vídeo multi-faixa concluído: {resultado['arquivo_mp4']} "
            f"({resultado['resolucao']} @ {resultado['fps']} fps, "
            f"{resultado['quadros_renderizados']} quadros, "
            f"{resultado['ms_por_quadro']:.1f} ms/frame, "
            f"backend={resultado['backend']})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
