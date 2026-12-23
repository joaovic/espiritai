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
VERSION_FILE = RAIZ / "version.txt"
REPO_URL = "https://github.com/joaovic/espiritai"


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
    permitir_url_local: bool = True

    server_version = f"EspiritAI/{APP_VERSION}"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        if getattr(self.server, "silencioso", False):
            return
        super().log_message(format, *args)

    def _send_json(self, payload: Any, status: int = 200) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(raw)

    def _send_error_json(self, status: int, mensagem: str) -> None:
        self._send_json({"erro": mensagem, "status": status}, status=status)

    def _send_static(self, rel_path: str) -> None:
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

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if not path.startswith("/api/"):
            self._send_static(path)
            return

        if path == "/api/llm/provedores":
            self._send_json(llm_mod.obter_catalogo_provedores(self.permitir_url_local))
            return

        if path == "/api/llm/status":
            self._send_json(self._status_llm_payload())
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
) -> ThreadingHTTPServer:
    allow_local = _resolver_permitir_url_local(host, permitir_url_local)
    handler_cls = type(
        "BoundEspiritAIHandler",
        (EspiritAIHandler,),
        {
            "db_path": Path(db_path),
            "static_dir": STATIC_DIR,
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
