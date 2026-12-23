#!/usr/bin/env python3
"""Servidor HTTP local do aplicativo Web MVP do EspiritAI (Fase 5).

Zero dependências externas (apenas biblioteca padrão Python + SQLite compilado).
Serve a API REST em ``/api/*`` e a interface estática em ``web/static/``.

Uso:
    python3 web/servidor.py [--host 127.0.0.1] [--port 8080] [--db build/espiritai.db]
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import sys
import urllib.parse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

WEB_DIR = Path(__file__).resolve().parent
RAIZ = WEB_DIR.parent
STATIC_DIR = WEB_DIR / "static"
DB_PADRAO = RAIZ / "build" / "espiritai.db"
ROTEIRO_PADRAO = RAIZ / "video" / "roteiro_canone.json"
VIDEO_DIR_PADRAO = RAIZ / "build" / "video"
VERSION_FILE = RAIZ / "version.txt"
REPO_URL = "https://github.com/joaovic/espiritai"

COSMOS_MEDIA_WHITELIST: dict[str, tuple[tuple[str, str], ...]] = {
    "trilha_orquestral": (
        ("trilha_orquestral.m4a", "audio/mp4"),
        ("trilha_orquestral.wav", "audio/wav"),
    ),
    "trilha_narrada": (
        ("trilha_narrada.m4a", "audio/mp4"),
        ("trilha_narrada.wav", "audio/wav"),
    ),
    "video": (
        ("sinfonia_das_moradas_1080p60.mp4", "video/mp4"),
        ("sinfonia_das_moradas_preview_720p30.mp4", "video/mp4"),
    ),
}

COSMOS_MEDIA_COMMANDS: dict[str, str] = {
    "trilha_orquestral": "python3 video/gerar_audio.py",
    "trilha_narrada": "python3 video/gerar_audio.py",
    "video": "python3 video/renderizar.py --preset master",
}

COSMOS_LEGENDAS_WHITELIST: dict[str, str] = {
    "poetica": "legendas_poetica.srt",
    "n1": "legendas_n1.srt",
    "completa": "legendas_completa.srt",
}

COSMOS_COMANDO_GERAR_VIDEO = "python3 video/renderizar.py --preset master"
STREAM_CHUNK_SIZE = 64 * 1024


def ler_versao_app() -> str:
    try:
        txt = VERSION_FILE.read_text(encoding="utf-8").strip()
        if txt:
            return txt
    except OSError:
        pass
    return "0.1.0"


APP_VERSION = ler_versao_app()

if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from ferramentas import buscar as b  # noqa: E402
from web import crivo as c  # noqa: E402
from web import llm as llm_mod  # noqa: E402

mimetypes.add_type("application/javascript; charset=utf-8", ".js")
mimetypes.add_type("application/javascript; charset=utf-8", ".mjs")
mimetypes.add_type("text/css; charset=utf-8", ".css")
mimetypes.add_type("image/svg+xml", ".svg")
mimetypes.add_type("video/mp4", ".mp4")
mimetypes.add_type("audio/mp4", ".m4a")
mimetypes.add_type("audio/wav", ".wav")


def _sanitizar_nome_recurso(bruto: str) -> str:
    decodificado = urllib.parse.unquote(bruto)
    limpo = "".join(ch for ch in decodificado if ch.isprintable()).strip()
    return limpo[:120]


def _resolver_midia_cosmos(video_dir: Path, recurso: str) -> tuple[Path, str] | None:
    candidatos = COSMOS_MEDIA_WHITELIST.get(recurso)
    if not candidatos:
        return None
    base = video_dir.resolve()
    for nome_arquivo, mime in candidatos:
        alvo = (base / nome_arquivo).resolve()
        if base in alvo.parents and alvo.is_file():
            return alvo, mime
    return None


def _resolver_legenda_cosmos(video_dir: Path, variante: str) -> Path | None:
    nome = COSMOS_LEGENDAS_WHITELIST.get(variante)
    if not nome:
        return None
    base = video_dir.resolve()
    alvo = (base / nome).resolve()
    if base not in alvo.parents or not alvo.is_file():
        return None
    return alvo


def _converter_srt_para_vtt(conteudo_srt: str) -> str:
    """Converte SRT (UTF-8, timestamps com vírgula) em WebVTT para `<track>` no navegador."""
    texto = (
        conteudo_srt.lstrip("\ufeff")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .strip("\n")
    )
    linhas: list[str] = []
    for linha in texto.split("\n"):
        if "-->" in linha and "," in linha:
            linha = linha.replace(",", ".")
        linhas.append(linha)
    return "WEBVTT\n\n" + "\n".join(linhas) + "\n"


def _cosmos_status_payload(roteiro_path: Path, video_dir: Path) -> dict[str, Any]:
    base = video_dir.resolve()
    master = (base / "sinfonia_das_moradas_1080p60.mp4").resolve()
    preview = (base / "sinfonia_das_moradas_preview_720p30.mp4").resolve()
    master_ok = base in master.parents and master.is_file()
    preview_ok = base in preview.parents and preview.is_file()
    legendas = {
        variante: f"/api/cosmos/legendas/{variante}.vtt"
        for variante in COSMOS_LEGENDAS_WHITELIST
        if _resolver_legenda_cosmos(video_dir, variante) is not None
    }
    return {
        "roteiro_disponivel": roteiro_path.is_file(),
        "trilha_orquestral_disponivel": _resolver_midia_cosmos(video_dir, "trilha_orquestral") is not None,
        "trilha_narrada_disponivel": _resolver_midia_cosmos(video_dir, "trilha_narrada") is not None,
        "video_master_disponivel": master_ok,
        "video_preview_disponivel": preview_ok,
        "video_disponivel": master_ok or preview_ok,
        "legendas_disponiveis": bool(legendas),
        "legendas": legendas,
        "urls": {
            "trilha_orquestral": "/api/cosmos/midia/trilha_orquestral",
            "trilha_narrada": "/api/cosmos/midia/trilha_narrada",
            "video_mp4": "/api/cosmos/midia/video",
        },
        "comando_gerar_video": COSMOS_COMANDO_GERAR_VIDEO,
    }


def _parse_range_header(header_val: str | None, total: int) -> tuple[int, int] | None | str:
    """Interpreta cabeçalho HTTP Range simples (bytes=start-end).

    Retorna:
      - None: sem cabeçalho Range (enviar 200 completo)
      - (start, end): intervalo válido inclusivo (enviar 206)
      - "invalid": cabeçalho inválido ou fora dos limites (enviar 416)
    """
    if not header_val:
        return None
    spec = header_val.strip()
    if not spec.lower().startswith("bytes="):
        return "invalid"
    faixas = spec[6:].strip().split(",")
    if len(faixas) != 1:
        return "invalid"
    partes = faixas[0].strip().split("-", 1)
    if len(partes) != 2:
        return "invalid"
    inicio_str, fim_str = partes[0].strip(), partes[1].strip()
    if total <= 0:
        return "invalid"
    try:
        if inicio_str == "":
            if fim_str == "":
                return "invalid"
            sufixo = int(fim_str)
            if sufixo <= 0:
                return "invalid"
            inicio = max(0, total - sufixo)
            fim = total - 1
        else:
            inicio = int(inicio_str)
            fim = total - 1 if fim_str == "" else int(fim_str)
    except ValueError:
        return "invalid"
    if inicio < 0 or fim < inicio or inicio >= total:
        return "invalid"
    return (inicio, min(fim, total - 1))


def _parse_int(qs: dict[str, list[str]], chave: str, padrao: int, minimo: int = 1, maximo: int = 200) -> int:
    bruto = (qs.get(chave) or [None])[0]
    if bruto is None:
        return padrao
    try:
        val = int(bruto)
    except ValueError:
        return padrao
    return max(minimo, min(maximo, val))


def _parse_bool(qs: dict[str, list[str]], chave: str, padrao: bool = False) -> bool:
    bruto = (qs.get(chave) or [None])[0]
    if bruto is None:
        return padrao
    return bruto.lower() in ("1", "true", "sim", "yes")


class EspiritAIHandler(BaseHTTPRequestHandler):
    db_path: Path = DB_PADRAO
    static_dir: Path = STATIC_DIR
    roteiro_path: Path = ROTEIRO_PADRAO
    video_dir: Path = VIDEO_DIR_PADRAO
    permitir_url_local: bool = True

    server_version = f"EspiritAI/{APP_VERSION}"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        if getattr(self.server, "silencioso", False):
            return
        super().log_message(format, *args)

    def _send_json(self, payload: Any, status: int = 200, *, head_only: bool = False) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if not head_only:
            self.wfile.write(raw)

    def _send_error_json(self, status: int, mensagem: str, *, head_only: bool = False) -> None:
        self._send_json({"erro": mensagem, "status": status}, status=status, head_only=head_only)

    def _send_cosmos_midia(self, recurso_bruto: str, *, head_only: bool = False) -> None:
        # Validação estrita contra whitelist fechada ANTES de tocar o filesystem.
        if recurso_bruto not in COSMOS_MEDIA_WHITELIST:
            nome = _sanitizar_nome_recurso(recurso_bruto) or "(vazio)"
            self._send_error_json(
                HTTPStatus.NOT_FOUND,
                f"Recurso de mídia desconhecido: {nome}",
                head_only=head_only,
            )
            return

        achado = _resolver_midia_cosmos(self.video_dir, recurso_bruto)
        if achado is None:
            cmd = COSMOS_MEDIA_COMMANDS[recurso_bruto]
            self._send_error_json(
                HTTPStatus.NOT_FOUND,
                f"Mídia ainda não gerada: {recurso_bruto}. Execute '{cmd}'.",
                head_only=head_only,
            )
            return

        alvo, mime = achado
        total = alvo.stat().st_size
        faixa = _parse_range_header(self.headers.get("Range"), total)

        if faixa == "invalid":
            self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
            self.send_header("Content-Range", f"bytes */{total}")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", "0")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            return

        if faixa is None:
            inicio = 0
            fim = max(0, total - 1)
            tamanho = total
            self.send_response(HTTPStatus.OK)
        else:
            inicio, fim = faixa
            tamanho = fim - inicio + 1
            self.send_response(HTTPStatus.PARTIAL_CONTENT)
            self.send_header("Content-Range", f"bytes {inicio}-{fim}/{total}")

        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(tamanho))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if recurso_bruto == "video":
            self.send_header("Content-Disposition", f'inline; filename="{alvo.name}"')
        self.end_headers()

        if head_only or tamanho == 0:
            return

        restante = tamanho
        try:
            with alvo.open("rb") as fh:
                fh.seek(inicio)
                while restante > 0:
                    bloco = fh.read(min(STREAM_CHUNK_SIZE, restante))
                    if not bloco:
                        break
                    self.wfile.write(bloco)
                    restante -= len(bloco)
        except (BrokenPipeError, ConnectionResetError):
            return

    def _send_cosmos_legenda(self, recurso_bruto: str, *, head_only: bool = False) -> None:
        variante = recurso_bruto[:-4] if recurso_bruto.endswith(".vtt") else recurso_bruto
        if variante not in COSMOS_LEGENDAS_WHITELIST:
            nome = _sanitizar_nome_recurso(recurso_bruto) or "(vazio)"
            self._send_error_json(
                HTTPStatus.NOT_FOUND,
                f"Legenda desconhecida: {nome}",
                head_only=head_only,
            )
            return

        alvo = _resolver_legenda_cosmos(self.video_dir, variante)
        if alvo is None:
            self._send_error_json(
                HTTPStatus.NOT_FOUND,
                f"Legenda ainda não gerada: {variante}. Execute 'python3 video/gerar_audio.py'.",
                head_only=head_only,
            )
            return

        try:
            conteudo_srt = alvo.read_text(encoding="utf-8")
        except OSError as exc:
            self._send_error_json(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                f"Erro ao ler legenda {variante}: {exc}",
                head_only=head_only,
            )
            return

        vtt = _converter_srt_para_vtt(conteudo_srt).encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/vtt; charset=utf-8")
        self.send_header("Content-Length", str(len(vtt)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if not head_only:
            self.wfile.write(vtt)

    def _send_static(self, rel_path: str, *, head_only: bool = False) -> None:
        base = self.static_dir.resolve()
        limpo = urllib.parse.unquote(rel_path).lstrip("/")
        if not limpo:
            limpo = "index.html"
        alvo = (base / limpo).resolve()
        if base not in alvo.parents and alvo != base:
            self._send_error_json(HTTPStatus.FORBIDDEN, "Caminho inválido.")
            return
        if not alvo.is_file():
            # Fallback SPA para rotas da interface (não para /api/ ou arquivos com extensão)
            if "." not in Path(limpo).name:
                alvo = base / "index.html"
            else:
                self._send_error_json(HTTPStatus.NOT_FOUND, "Arquivo não encontrado.")
                return
        ctype, _ = mimetypes.guess_type(str(alvo))
        if not ctype:
            ctype = "application/octet-stream"
        if ctype.startswith("text/") and "charset" not in ctype:
            ctype = f"{ctype}; charset=utf-8"
        dados = alvo.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if not head_only:
            self.wfile.write(dados)

    def _ler_json_body(self) -> dict[str, Any] | None:
        tamanho_str = self.headers.get("Content-Length") or "0"
        try:
            tamanho = int(tamanho_str)
        except ValueError:
            self._send_error_json(HTTPStatus.BAD_REQUEST, "Content-Length inválido.")
            return None
        if tamanho > 64 * 1024:
            self._send_error_json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "Texto excede o limite de 64 KB.")
            return None

        bruto = self.rfile.read(tamanho) if tamanho > 0 else b"{}"
        try:
            payload = json.loads(bruto.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_error_json(HTTPStatus.BAD_REQUEST, "JSON inválido.")
            return None
        if not isinstance(payload, dict):
            self._send_error_json(HTTPStatus.BAD_REQUEST, "Corpo deve ser um objeto JSON.")
            return None
        return payload

    def _status_llm_payload(self) -> dict[str, Any]:
        st = llm_mod.obter_status_llm()
        st["permite_url_local"] = bool(self.permitir_url_local)
        return st

    def do_HEAD(self) -> None:  # noqa: N802
        self._handle_get_or_head(head_only=True)

    def do_GET(self) -> None:  # noqa: N802
        self._handle_get_or_head(head_only=False)

    def _handle_get_or_head(self, *, head_only: bool = False) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if not path.startswith("/api/"):
            self._send_static(path, head_only=head_only)
            return

        if path == "/api/cosmos/status":
            self._send_json(_cosmos_status_payload(self.roteiro_path, self.video_dir), head_only=head_only)
            return

        if path == "/api/cosmos/roteiro":
            if not self.roteiro_path.is_file():
                self._send_error_json(
                    HTTPStatus.NOT_FOUND,
                    f"Roteiro canônico não encontrado em {self.roteiro_path.name}.",
                    head_only=head_only,
                )
                return
            try:
                manifesto = json.loads(self.roteiro_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                self._send_error_json(
                    HTTPStatus.INTERNAL_SERVER_ERROR,
                    f"Erro ao ler roteiro canônico: {exc}",
                    head_only=head_only,
                )
                return
            if not isinstance(manifesto, dict):
                self._send_error_json(
                    HTTPStatus.INTERNAL_SERVER_ERROR,
                    "Roteiro canônico inválido (esperado objeto JSON).",
                    head_only=head_only,
                )
                return
            manifesto["status"] = _cosmos_status_payload(self.roteiro_path, self.video_dir)
            self._send_json(manifesto, head_only=head_only)
            return

        if path.startswith("/api/cosmos/midia/"):
            recurso_bruto = path[len("/api/cosmos/midia/"):]
            self._send_cosmos_midia(recurso_bruto, head_only=head_only)
            return

        if path.startswith("/api/cosmos/legendas/"):
            recurso_bruto = path[len("/api/cosmos/legendas/"):]
            self._send_cosmos_legenda(recurso_bruto, head_only=head_only)
            return

        if path == "/api/llm/provedores":
            self._send_json(llm_mod.obter_catalogo_provedores(self.permitir_url_local), head_only=head_only)
            return

        if path == "/api/llm/status":
            self._send_json(self._status_llm_payload(), head_only=head_only)
            return

        try:
            con = b.abrir_db(self.db_path)
        except FileNotFoundError as exc:
            self._send_error_json(HTTPStatus.SERVICE_UNAVAILABLE, str(exc))
            return

        try:
            if path == "/api/saude":
                resumo = c.obter_resumo_base(con)
                resumo["app"] = {
                    "versao": ler_versao_app(),
                    "repositorio": REPO_URL,
                }
                resumo["llm"] = self._status_llm_payload()
                self._send_json(resumo)
                return

            if path == "/api/obras":
                self._send_json({"obras": c.listar_obras(con)})
                return

            if path == "/api/buscar":
                q = (qs.get("q") or [""])[0]
                obra = (qs.get("obra") or [None])[0]
                voz = (qs.get("voz") or [None])[0]
                camada = (qs.get("camada") or [None])[0]
                limite = _parse_int(qs, "limite", 12, 1, 50)
                incluir_rev = _parse_bool(qs, "incluir_revogados", False)
                self._send_json(
                    c.buscar_avancada(
                        con, q, obra=obra, voz=voz, camada=camada,
                        limite=limite, incluir_revogados=incluir_rev,
                    )
                )
                return

            if path == "/api/nos":
                tipo = (qs.get("tipo") or [None])[0]
                status = (qs.get("status") or [None])[0]
                q = (qs.get("q") or [None])[0]
                incluir_rev = _parse_bool(qs, "incluir_revogados", False)
                limite = _parse_int(qs, "limite", 120, 1, 1000)
                self._send_json(
                    c.listar_nos(
                        con, tipo=tipo, status=status, q=q,
                        incluir_revogados=incluir_rev, limite=limite,
                    )
                )
                return

            if path.startswith("/api/nos/"):
                resto = urllib.parse.unquote(path[len("/api/nos/"):])
                if resto.endswith("/impacto"):
                    no_id = resto[: -len("/impacto")].strip("/")
                    imp = b.analisar_impacto(con, no_id)
                    if not imp:
                        self._send_error_json(HTTPStatus.NOT_FOUND, f"Nó não encontrado: {no_id}")
                        return
                    self._send_json(imp)
                    return
                no_id = resto.strip("/")
                no = c.inspecionar_no_completo(con, no_id)
                if not no:
                    self._send_error_json(HTTPStatus.NOT_FOUND, f"Nó não encontrado: {no_id}")
                    return
                self._send_json(no)
                return

            if path.startswith("/api/blocos/"):
                bloco_id = urllib.parse.unquote(path[len("/api/blocos/"):]).strip("/")
                bl = c.inspecionar_bloco_completo(con, bloco_id)
                if not bl:
                    self._send_error_json(HTTPStatus.NOT_FOUND, f"Bloco não encontrado: {bloco_id}")
                    return
                self._send_json(bl)
                return

            if path == "/api/grafo":
                foco = (qs.get("foco") or [None])[0]
                prof = _parse_int(qs, "profundidade", 1, 1, 3)
                incluir_rev = _parse_bool(qs, "incluir_revogados", False)
                tipos_raw = (qs.get("tipos") or [None])[0]
                tipos = {t.strip() for t in tipos_raw.split(",") if t.strip()} if tipos_raw else None
                self._send_json(
                    c.obter_grafo(
                        con, foco=foco, profundidade=prof,
                        incluir_revogados=incluir_rev, tipos=tipos,
                    )
                )
                return

            if path == "/api/verificacoes":
                self._send_json({"verificacoes": c.listar_verificacoes(con)})
                return

            if path.startswith("/api/verificacoes/"):
                vid = urllib.parse.unquote(path[len("/api/verificacoes/"):]).strip("/")
                ver = c.obter_verificacao(con, vid)
                if not ver:
                    self._send_error_json(HTTPStatus.NOT_FOUND, f"Verificação não encontrada: {vid}")
                    return
                self._send_json(ver)
                return

            self._send_error_json(HTTPStatus.NOT_FOUND, f"Endpoint não encontrado: {path}")
        except ValueError as exc:
            self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
        except Exception as exc:  # noqa: BLE001
            self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, f"Erro interno: {exc}")
        finally:
            con.close()

    def do_POST(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path not in ("/api/crivo", "/api/llm/modelos", "/api/llm/testar"):
            self._send_error_json(HTTPStatus.NOT_FOUND, f"Endpoint não encontrado: {parsed.path}")
            return

        payload = self._ler_json_body()
        if payload is None:
            return

        if parsed.path == "/api/llm/modelos":
            try:
                res = llm_mod.listar_modelos_provedor(
                    payload,
                    permitir_local=self.permitir_url_local,
                )
                self._send_json(res)
            except ValueError as exc:
                self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
            except llm_mod.ErroLLM as exc:
                self._send_error_json(HTTPStatus.BAD_GATEWAY, str(exc))
            except Exception as exc:  # noqa: BLE001
                msg = llm_mod._sanitizar_segredos(str(exc), str(payload.get("api_key") or ""))
                self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, f"Erro ao listar modelos: {msg}")
            return

        if parsed.path == "/api/llm/testar":
            try:
                res = llm_mod.testar_conexao_llm(
                    payload,
                    permitir_local=self.permitir_url_local,
                )
                self._send_json(res)
            except ValueError as exc:
                self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
            except llm_mod.ErroLLM as exc:
                self._send_error_json(HTTPStatus.BAD_GATEWAY, str(exc))
            except Exception as exc:  # noqa: BLE001
                msg = llm_mod._sanitizar_segredos(str(exc), str(payload.get("api_key") or ""))
                self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, f"Erro ao testar conexão: {msg}")
            return

        try:
            con = b.abrir_db(self.db_path)
        except FileNotFoundError as exc:
            self._send_error_json(HTTPStatus.SERVICE_UNAVAILABLE, str(exc))
            return

        try:
            texto = payload.get("texto") or ""
            obra = payload.get("obra")
            modo = payload.get("modo") or "auto"
            llm_config = payload.get("llm_config")
            if obra is not None and not isinstance(obra, str):
                raise ValueError("Campo 'obra' deve ser string.")
            if not isinstance(modo, str):
                raise ValueError("Campo 'modo' deve ser string.")
            if llm_config is not None and not isinstance(llm_config, dict):
                raise ValueError("Campo 'llm_config' deve ser um objeto JSON.")
            res = c.passar_pelo_crivo(
                con,
                str(texto),
                obra=obra,
                modo=modo,
                llm_config_usuario=llm_config,
                permitir_url_local=self.permitir_url_local,
            )
            self._send_json(res)
        except ValueError as exc:
            self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
        except Exception as exc:  # noqa: BLE001
            self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, f"Erro interno: {exc}")
        finally:
            con.close()


def _resolver_permitir_url_local(host: str, explicito: bool | None = None) -> bool:
    if explicito is not None:
        return bool(explicito)
    env_flag = (os.environ.get("ESPIRITAI_ALLOW_LOCAL_LLM_URL") or "").strip().lower()
    if env_flag in ("1", "true", "sim", "yes"):
        return True
    if env_flag in ("0", "false", "nao", "no"):
        return False
    return host.strip().lower() in ("127.0.0.1", "localhost", "::1")


def criar_servidor(
    host: str = "127.0.0.1",
    port: int = 8080,
    db_path: Path = DB_PADRAO,
    silencioso: bool = False,
    permitir_url_local: bool | None = None,
    roteiro_path: Path = ROTEIRO_PADRAO,
    video_dir: Path = VIDEO_DIR_PADRAO,
) -> ThreadingHTTPServer:
    allow_local = _resolver_permitir_url_local(host, permitir_url_local)
    handler_cls = type(
        "BoundEspiritAIHandler",
        (EspiritAIHandler,),
        {
            "db_path": Path(db_path),
            "static_dir": STATIC_DIR,
            "roteiro_path": Path(roteiro_path),
            "video_dir": Path(video_dir),
            "permitir_url_local": allow_local,
        },
    )
    srv = ThreadingHTTPServer((host, port), handler_cls)
    srv.silencioso = silencioso  # type: ignore[attr-defined]
    return srv


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="127.0.0.1", help="interface de escuta (padrão: 127.0.0.1)")
    ap.add_argument("--port", type=int, default=8080, help="porta HTTP (padrão: 8080)")
    ap.add_argument("--db", type=Path, default=DB_PADRAO, help="caminho de build/espiritai.db")
    args = ap.parse_args()

    if not args.db.exists():
        print(
            f"ERRO: banco compilado não encontrado em {args.db}. "
            "Rode primeiro: python3 ferramentas/compilar.py",
            file=sys.stderr,
        )
        return 1

    llm_mod.carregar_env_arquivo(RAIZ / ".env")
    srv = criar_servidor(args.host, args.port, args.db)
    llm_st = llm_mod.obter_status_llm()
    print(f"EspiritAI MVP rodando em http://{args.host}:{args.port}")
    print(f"  Banco: {args.db}")
    print(f"  Motor: {'LLM aterrado (' + str(llm_st['provedor']) + ' · ' + str(llm_st['modelo']) + ')' if llm_st['disponivel'] else 'Local (V01–V20 + triagem FTS5/grafo)'}")
    print("  Pressione Ctrl+C para encerrar.")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor encerrado.")
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
