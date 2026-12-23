#!/usr/bin/env python3
"""Integração opcional com LLM aterrado + trava anti-alucinação (M-ANTI-ALUCINACAO).

Zero dependências externas (apenas urllib da biblioteca padrão Python).
Suporta:
  - OpenAI ou endpoints compatíveis (OpenRouter, Groq, DeepSeek, Ollama local)
    via ``OPENAI_API_KEY`` ou ``ESPIRITAI_LLM_BASE_URL`` + ``ESPIRITAI_LLM_MODEL``
    (também aceita prefixo legado ``CRIVARIUM_LLM_*``);
  - Anthropic Messages API via ``ANTHROPIC_API_KEY``;
  - Google Gemini API via ``GEMINI_API_KEY`` ou ``GOOGLE_API_KEY``.

Invariantes de segurança epistêmica (M-ANTI-ALUCINACAO):
  1. O modelo recebe apenas nós e blocos literais recuperados de ``build/espiritai.db``.
  2. Todo ``bloco_id`` e ``no_id`` devolvido pelo modelo é validado contra o SQLite;
     IDs inexistentes são descartados e registrados em ``alertas_auditoria``.
  3. Veredito categórico sem nenhum ``bloco_id`` válido é rebaixado automaticamente
     para ``NAO_ABORDADO`` (``confianca: 'baixa'``).
  4. Nenhuma chave de API é exposta em respostas HTTP ou logs.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

VEREDITOS_VALIDOS = {
    "COMPATIVEL",
    "COMPATIVEL_COM_RESSALVAS",
    "INCOMPATIVEL_DIRETO",
    "INCOMPATIVEL_DERIVADO",
    "TENSAO",
    "NAO_ABORDADO",
    "FORA_DO_ESCOPO",
    "COBERTURA_INSUFICIENTE",
}
VEREDITOS_CATEGORICOS = {
    "COMPATIVEL",
    "COMPATIVEL_COM_RESSALVAS",
    "INCOMPATIVEL_DIRETO",
    "INCOMPATIVEL_DERIVADO",
}
CONFIANCAS_VALIDAS = {"alta", "media", "baixa"}
OBRAS_PENTATEUCO = {"LE", "LM", "ESE", "CI", "AG"}
OBRAS_PERGUNTA_OBRIGATORIA = {"LE", "QEE", "OP"}

JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)
CTRL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class ErroLLM(RuntimeError):
    """Erro operacional ao consultar ou decodificar a resposta do LLM (sem vazar segredos)."""


def _sanitizar_segredos(texto: str, api_key: str = "") -> str:
    """Remove chaves de API, tokens Bearer e parâmetros sensíveis de URLs em mensagens."""
    limpo = str(texto or "")
    if api_key and len(api_key.strip()) >= 4:
        limpo = limpo.replace(api_key.strip(), "[oculto]")
    limpo = re.sub(r"([?&](?:key|api_key)=)[^&\s\"']+", r"\1[oculto]", limpo, flags=re.IGNORECASE)
    limpo = re.sub(r"(Bearer\s+)[A-Za-z0-9._-]+", r"\1[oculto]", limpo, flags=re.IGNORECASE)
    limpo = re.sub(r"\b(?:AIza|sk-ant-|sk-|AQ\.)[A-Za-z0-9._-]{6,}", "[chave-oculta]", limpo)
    return limpo


def _limpar_texto(valor: Any, max_len: int = 1200) -> str:
    if valor is None:
        return ""
    txt = CTRL_CHARS_RE.sub("", str(valor)).strip()
    txt = _sanitizar_segredos(txt)
    if len(txt) > max_len:
        txt = txt[: max_len - 1].rstrip() + "…"
    return txt


def carregar_env_arquivo(env_path: Path) -> None:
    """Carrega variáveis de um arquivo .env local sem sobrescrever o ambiente atual."""
    if not env_path.is_file():
        return
    for linha in env_path.read_text(encoding="utf-8").splitlines():
        limpa = linha.strip()
        if not limpa or limpa.startswith("#") or "=" not in limpa:
            continue
        chave, valor = limpa.split("=", 1)
        chave = chave.strip()
        valor = valor.strip().strip('"').strip("'")
        if chave and chave not in os.environ:
            os.environ[chave] = valor


@dataclass(frozen=True)
class ConfigLLM:
    provedor: str  # "openai_compat" | "anthropic" | "gemini"
    modelo: str
    base_url: str
    api_key: str
    timeout_s: int = 45


def _env_llm(env: dict[str, str], sufixo: str, padrao: str = "") -> str:
    """Lê ESPIRITAI_LLM_<sufixo> com fallback para o prefixo legado CRIVARIUM_LLM_<sufixo>."""
    return (
        env.get(f"ESPIRITAI_LLM_{sufixo}")
        or env.get(f"CRIVARIUM_LLM_{sufixo}")
        or padrao
    ).strip()


def detectar_config_llm(env: dict[str, str] | None = None) -> ConfigLLM | None:
    e = env if env is not None else os.environ
    forzado = _env_llm(e, "PROVIDER").lower()
    timeout_raw = _env_llm(e, "TIMEOUT", "45")
    try:
        timeout_s = max(5, min(120, int(timeout_raw)))
    except ValueError:
        timeout_s = 45

    openai_key = (_env_llm(e, "API_KEY") or e.get("OPENAI_API_KEY") or "").strip()
    base_url = _env_llm(e, "BASE_URL")
    anthropic_key = (e.get("ANTHROPIC_API_KEY") or "").strip()
    gemini_key = (e.get("GEMINI_API_KEY") or e.get("GOOGLE_API_KEY") or "").strip()
    modelo_env = _env_llm(e, "MODEL")

    if (forzado == "openai" or forzado == "openai_compat" or forzado == "ollama") or (
        not forzado and (base_url or openai_key)
    ):
        url = (base_url or "https://api.openai.com/v1").rstrip("/")
        # Ollama/local endpoints aceitam api_key vazia
        if url.startswith(("http://localhost", "http://127.0.0.1")) or openai_key:
            return ConfigLLM(
                provedor="openai_compat",
                modelo=modelo_env or ("llama3.1" if "11434" in url else "gpt-4o-mini"),
                base_url=url,
                api_key=openai_key,
                timeout_s=timeout_s,
            )

    if forzado == "anthropic" or (not forzado and anthropic_key):
        if anthropic_key:
            return ConfigLLM(
                provedor="anthropic",
                modelo=modelo_env or "claude-3-5-sonnet-latest",
                base_url=(base_url or "https://api.anthropic.com").rstrip("/"),
                api_key=anthropic_key,
                timeout_s=timeout_s,
            )

    if forzado == "gemini" or (not forzado and gemini_key):
        if gemini_key:
            return ConfigLLM(
                provedor="gemini",
                modelo=modelo_env or "gemini-3.5-flash-lite",
                base_url=(base_url or "https://generativelanguage.googleapis.com").rstrip("/"),
                api_key=gemini_key,
                timeout_s=timeout_s,
            )

    return None


def obter_status_llm(env: dict[str, str] | None = None) -> dict[str, Any]:
    cfg = detectar_config_llm(env)
    if not cfg:
        return {
            "disponivel": False,
            "provedor": None,
            "modelo": None,
            "modo_padrao": "local",
            "mensagem": (
                "Nenhum LLM configurado. O EspiritAI funciona normalmente em modo local "
                "(casos auditados V01–V20 + triagem FTS5 e grafo). Para habilitar análise "
                "profunda de textos livres, configure .env a partir de .env.example."
            ),
        }
    return {
        "disponivel": True,
        "provedor": cfg.provedor,
        "modelo": cfg.modelo,
        "modo_padrao": "llm",
        "mensagem": f"LLM aterrado ativo ({cfg.provedor} · {cfg.modelo}) com trava anti-alucinação.",
    }


def _extrair_json(texto: str) -> dict[str, Any]:
    bruto = str(texto or "").strip()
    if not bruto:
        raise ValueError("Resposta do LLM veio vazia (JSON ausente).")
    m = JSON_BLOCK_RE.search(bruto)
    if m:
        bruto = m.group(1)
    else:
        i = bruto.find("{")
        j = bruto.rfind("}")
        if i == -1 or j <= i:
            raise ValueError("Resposta do LLM não contém objeto JSON completo (JSON malformado ou truncado).")
        bruto = bruto[i: j + 1]
    try:
        obj = json.loads(bruto)
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON malformado ou truncado na resposta do LLM ({exc.msg}).") from exc
    if not isinstance(obj, dict):
        raise ValueError("Resposta do LLM não é um objeto JSON.")
    return obj


def _montar_prompts(texto_usuario: str, contexto: dict[str, Any]) -> tuple[str, str]:
    sistema = (
        "Você é o motor racional do EspiritAI. Avalie a coerência da entrada do usuário "
        "EXCLUSIVAMENTE com base nas evidências fornecidas abaixo (Camada 0 e Camadas 1–4).\n"
        "Hierarquia de fontes (M-HIERARQUIA):\n"
        "- Nível 1 primário (núcleo normativo): Pentateuco Espírita (LE, LM, ESE, CI, AG). "
        "Tem precedência normativa principal na avaliação de coerência.\n"
        "- Nível 1 complementar (apoio histórico do Codificador): OP (Obras Póstumas), QEE "
        "(O que é o Espiritismo) e RE-1858 a RE-1869 (Revista Espírita). Complementam, ilustram "
        "e contextualizam o Pentateuco, nunca o revogam silenciosamente; diante de eventual "
        "divergência ou evolução histórica, registre TENSAO e priorize o Pentateuco.\n"
        "Regras obrigatórias (M-ANTI-ALUCINACAO):\n"
        "1. NUNCA invente IDs de bloco (bloco_id) ou IDs de nó (no_id). Use apenas os IDs exatos listados no contexto.\n"
        "2. Regra contextual estrita: em LE, QEE e OP, NUNCA interprete ou cite uma resposta isoladamente sem considerar e preservar sua pergunta/subpergunta original.\n"
        "3. Todo veredito categórico (COMPATIVEL, COMPATIVEL_COM_RESSALVAS, INCOMPATIVEL_DIRETO, INCOMPATIVEL_DERIVADO) exige ao menos um bloco_id válido citado.\n"
        "4. Se as evidências não cobrirem integralmente as afirmações, marque cobertura_completa como false e use NAO_ABORDADO, COBERTURA_INSUFICIENTE ou TENSAO.\n"
        "5. Separe a entrada em afirmações atômicas (A1, A2, ...).\n"
        "6. Responda SOMENTE com um objeto JSON válido no formato:\n"
        "{\n"
        '  "titulo": "síntese curta em pt-BR",\n'
        '  "formulacao_caridosa": "reformulação fiel e clara da entrada",\n'
        '  "veredito_geral": "COMPATIVEL|COMPATIVEL_COM_RESSALVAS|INCOMPATIVEL_DIRETO|INCOMPATIVEL_DERIVADO|TENSAO|NAO_ABORDADO|FORA_DO_ESCOPO|COBERTURA_INSUFICIENTE",\n'
        '  "confianca": "alta|media|baixa",\n'
        '  "cobertura_completa": false,\n'
        '  "ressalva_geral": "limites, hierarquia das fontes ou nuances importantes",\n'
        '  "afirmacoes_atomicas": [\n'
        "    {\n"
        '      "id": "A1",\n'
        '      "enunciado": "afirmação atômica avaliada",\n'
        '      "veredito": "COMPATIVEL|COMPATIVEL_COM_RESSALVAS|INCOMPATIVEL_DIRETO|INCOMPATIVEL_DERIVADO|TENSAO|NAO_ABORDADO|FORA_DO_ESCOPO|COBERTURA_INSUFICIENTE",\n'
        '      "confianca": "alta|media|baixa",\n'
        '      "explicacao": "argumentação lógica clara e concisa em pt-BR",\n'
        '      "blocos_citados": ["LE-q0013-3"],\n'
        '      "nos_citados": ["PR-DEUS-CAUSA-ATRIBUTOS"]\n'
        "    }\n"
        "  ]\n"
        "}"
    )

    linhas = [f"ENTRADA DO USUÁRIO:\n{texto_usuario}\n", "=== CONTEXTO AUTORIZADO DA BASE ==="]
    ics = contexto.get("incompativeis_conhecidas") or []
    if ics:
        linhas.append("\n[Teses incompatíveis registradas]")
        for ic in ics[:8]:
            nota = f" ({ic['nota']})" if ic.get("nota") else ""
            linhas.append(f"- {ic['principio_id']} [{ic['tipo_incompatibilidade']}]: {ic['tese']}{nota}")

    nos = (contexto.get("nos") or []) + (contexto.get("nos_expandidos_por_grafo") or [])
    vistos_no: set[str] = set()
    if nos:
        linhas.append("\n[Princípios, Conceitos e Proposições]")
        for n in nos:
            if n["id"] in vistos_no:
                continue
            vistos_no.add(n["id"])
            en = n.get("enunciado") or n.get("titulo") or ""
            linhas.append(f"- {n['id']} [{n['tipo']}]: {en}")
            if len(vistos_no) >= 16:
                break

    blocos = (contexto.get("blocos_relacionados_grafo") or []) + (contexto.get("blocos_busca_direta") or [])
    vistos_bl: set[str] = set()
    if blocos:
        linhas.append("\n[Blocos literais (Camada 0)]")
        for bl in blocos:
            bid = bl["id"]
            if bid in vistos_bl:
                continue
            obra = str(bl.get("obra") or "")
            tipo_bl = str(bl.get("tipo") or "")
            perg = bl.get("pergunta_questao")
            if obra in OBRAS_PERGUNTA_OBRIGATORIA and tipo_bl == "resposta" and not perg:
                continue
            vistos_bl.add(bid)
            camada_h = "Pentateuco · primário" if obra in OBRAS_PENTATEUCO else "Apoio · complementar"
            txt = (bl.get("texto") or "").strip()
            if len(txt) > 550:
                txt = txt[:550] + "…"
            if perg and tipo_bl not in ("pergunta", "subpergunta"):
                linhas.append(
                    f"- {bid} ({obra} · {camada_h} · {tipo_bl})\n"
                    f"  Pergunta original: {perg}\n"
                    f"  Texto: {txt}"
                )
            else:
                linhas.append(f"- {bid} ({obra} · {camada_h} · {tipo_bl}): {txt}")
            if len(vistos_bl) >= 14:
                break

    return sistema, "\n".join(linhas)


def _ler_detalhe_http_error(err: urllib.error.HTTPError, api_key: str) -> str:
    try:
        bruto = err.read(4096).decode("utf-8", errors="replace")
    except Exception:
        bruto = ""
    if not bruto:
        return ""
    try:
        obj = json.loads(bruto)
        if isinstance(obj, dict):
            erro = obj.get("error")
            if isinstance(erro, dict):
                partes = [
                    str(erro.get("status") or ""),
                    str(erro.get("message") or ""),
                ]
                for d in erro.get("details") or []:
                    if isinstance(d, dict) and d.get("reason"):
                        partes.append(str(d["reason"]))
                msg = " · ".join(p for p in partes if p)
                if msg:
                    return _sanitizar_segredos(msg, api_key)
    except Exception:
        pass
    return _sanitizar_segredos(bruto[:300], api_key)


def _diagnosticar_erro_http(err: urllib.error.HTTPError, cfg: ConfigLLM) -> str:
    code = int(getattr(err, "code", 0) or 0)
    detalhe = _ler_detalhe_http_error(err, cfg.api_key)
    detalhe_up = detalhe.upper()

    if code == 401:
        if cfg.provedor == "gemini" and "ACCESS_TOKEN_TYPE_UNSUPPORTED" in detalhe_up:
            return (
                "Credencial recusada pelo Gemini (HTTP 401 · ACCESS_TOKEN_TYPE_UNSUPPORTED): "
                "o Google AI Studio agora gera chaves `AQ.` vinculadas a conta de serviço (além de `AIza...`). "
                "Verifique no Google Cloud Console a ativação/restrição da Gemini API "
                "(`generativelanguage.googleapis.com`), confira a chave sem aspas no .env e "
                "use um modelo válido como `gemini-3.5-flash-lite` ou `gemini-4-hydrogen` "
                "(ou configure outro provedor, ex.: Ollama local ou OpenAI)."
            )
        if cfg.provedor == "gemini":
            sufixo = f" ({detalhe[:160]})" if detalhe else ""
            return (
                f"Falha de autenticação no provedor gemini (HTTP 401{sufixo}). "
                "O Google AI Studio agora gera chaves `AQ.` vinculadas a conta de serviço: "
                "verifique a ativação e eventuais restrições da Gemini API (`generativelanguage.googleapis.com`) "
                "no Google Cloud Console, confira a chave sem aspas no .env e utilize um modelo válido como "
                "`gemini-3.5-flash-lite` ou `gemini-4-hydrogen` (ou modo local / Ollama)."
            )
        return (
            f"Falha de autenticação no provedor {cfg.provedor} (HTTP 401). "
            "Verifique a chave configurada em .env ou utilize o modo local / Ollama."
        )

    if code == 403:
        return (
            f"Acesso negado pelo provedor {cfg.provedor} (HTTP 403 para o modelo `{cfg.modelo}`). "
            "Verifique permissões da conta/chave ou alterne para `gemini-3.5-flash-lite` / Ollama local."
        )

    if code == 404:
        return (
            f"Modelo ou endpoint não encontrado no provedor {cfg.provedor} "
            f"(HTTP 404 para `{cfg.modelo}`). Verifique `ESPIRITAI_LLM_MODEL` "
            "(ex.: `gemini-3.5-flash-lite`, `gemini-4-hydrogen`, `gpt-4o-mini` ou `llama3.1` no Ollama) e a URL base."
        )

    if code == 429:
        return (
            f"Limite de requisições ou cota excedida no provedor {cfg.provedor} (HTTP 429). "
            "Aguarde antes de tentar novamente ou use `gemini-3.5-flash-lite` / Ollama local."
        )

    sufixo = f" ({detalhe[:160]})" if detalhe else ""
    return (
        f"Erro HTTP {code} ao consultar {cfg.provedor} ({cfg.modelo}){sufixo}. "
        "Verifique o serviço ou utilize o modo local."
    )


def _chamar_http_json(
    url: str,
    payload: dict[str, Any],
    headers: dict[str, str],
    timeout_s: int,
    cfg: ConfigLLM | None = None,
) -> dict[str, Any]:
    dados = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=dados, headers=headers, method="POST")
    api_key = cfg.api_key if cfg else ""
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        try:
            if cfg is not None:
                msg = _diagnosticar_erro_http(err, cfg)
            else:
                msg = f"Erro HTTP {err.code} ao consultar LLM."
        finally:
            err.close()
        raise ErroLLM(_sanitizar_segredos(msg, api_key)) from None
    except urllib.error.URLError as err:
        razao = _sanitizar_segredos(str(getattr(err, "reason", err)), api_key)
        alvo = f"{cfg.provedor} ({cfg.modelo})" if cfg else "LLM"
        raise ErroLLM(f"Falha de conexão com {alvo}: {razao}") from None
    except (TimeoutError, OSError) as err:
        det = _sanitizar_segredos(str(err), api_key)
        alvo = f"{cfg.provedor} ({cfg.modelo})" if cfg else "LLM"
        raise ErroLLM(f"Tempo esgotado ou erro de rede ao consultar {alvo}: {det}") from None
    except json.JSONDecodeError as err:
        raise ErroLLM(f"Resposta HTTP inválida do provedor LLM ({err.msg}).") from None


def chamar_llm(cfg: ConfigLLM, sistema: str, usuario: str) -> str:
    if cfg.provedor == "openai_compat":
        headers = {"Content-Type": "application/json"}
        if cfg.api_key:
            headers["Authorization"] = f"Bearer {cfg.api_key}"
        payload = {
            "model": cfg.modelo,
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": sistema},
                {"role": "user", "content": usuario},
            ],
        }
        res = _chamar_http_json(f"{cfg.base_url}/chat/completions", payload, headers, cfg.timeout_s, cfg=cfg)
        choices = res.get("choices") or []
        if not choices or not isinstance(choices[0], dict) or "message" not in choices[0]:
            raise ErroLLM(f"Resposta inesperada do provedor {cfg.provedor} (sem campo choices/message).")
        return str(choices[0]["message"].get("content") or "")

    if cfg.provedor == "anthropic":
        headers = {
            "Content-Type": "application/json",
            "x-api-key": cfg.api_key,
            "anthropic-version": "2023-06-01",
        }
        payload = {
            "model": cfg.modelo,
            "max_tokens": 1400,
            "temperature": 0.1,
            "system": sistema,
            "messages": [{"role": "user", "content": usuario}],
        }
        res = _chamar_http_json(f"{cfg.base_url}/v1/messages", payload, headers, cfg.timeout_s, cfg=cfg)
        partes = [p.get("text", "") for p in res.get("content") or [] if isinstance(p, dict) and p.get("type") == "text"]
        if not partes:
            raise ErroLLM("Resposta vazia da API Anthropic.")
        return "\n".join(partes)

    if cfg.provedor == "gemini":
        modelo_norm = cfg.modelo.strip().removeprefix("google/").removeprefix("models/")
        url = f"{cfg.base_url}/v1beta/models/{modelo_norm}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": cfg.api_key,
        }
        payload = {
            "systemInstruction": {"parts": [{"text": sistema}]},
            "contents": [{"role": "user", "parts": [{"text": usuario}]}],
            "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
        }
        res = _chamar_http_json(url, payload, headers, cfg.timeout_s, cfg=cfg)
        cands = res.get("candidates") or []
        if not cands:
            raise ErroLLM("Resposta vazia da API Gemini (nenhum candidato retornado).")
        partes = ((cands[0].get("content") or {}).get("parts")) or []
        if not partes or "text" not in partes[0]:
            raise ErroLLM("Resposta inesperada da API Gemini (sem texto em candidates).")
        return str(partes[0]["text"])

    raise ValueError(f"Provedor LLM desconhecido: {cfg.provedor}")


def _bloco_resposta_tem_pergunta(con: sqlite3.Connection, unidade_id: str, ordem: int) -> bool:
    row = con.execute(
        """
        SELECT 1 FROM blocos
        WHERE unidade_id = ? AND tipo IN ('pergunta', 'subpergunta') AND ordem < ?
        LIMIT 1
        """,
        (unidade_id, ordem),
    ).fetchone()
    if row is not None:
        return True
    row_first = con.execute(
        "SELECT 1 FROM blocos WHERE unidade_id = ? AND tipo = 'pergunta' AND ordem < ? LIMIT 1",
        (unidade_id, ordem),
    ).fetchone()
    return row_first is not None


def validar_resposta_llm(con: sqlite3.Connection, bruto: dict[str, Any]) -> dict[str, Any]:
    """Aplica trava anti-alucinação estrita validando cada ID e contexto contra build/espiritai.db."""
    if not isinstance(bruto, dict):
        raise ValueError("Estrutura de resposta do LLM inválida (esperado objeto JSON).")

    alertas: list[str] = []

    def filtrar_blocos(ids: Any) -> list[str]:
        if ids is None:
            return []
        if not isinstance(ids, list):
            alertas.append("Campo blocos_citados inválido (esperado lista); citações ignoradas.")
            return []
        validos: list[str] = []
        for raw in ids:
            bid = _limpar_texto(raw, max_len=80)
            if not bid:
                continue
            row = con.execute(
                "SELECT id, unidade_id, obra, ordem, tipo FROM blocos WHERE id = ?",
                (bid,),
            ).fetchone()
            if not row:
                alertas.append(f"bloco_id inexistente removido pela trava anti-alucinação: {bid}")
                continue
            _, unidade_id, obra, ordem, tipo_bl = row[0], row[1], row[2], row[3], row[4]
            if obra in OBRAS_PERGUNTA_OBRIGATORIA and tipo_bl == "resposta":
                if not _bloco_resposta_tem_pergunta(con, str(unidade_id), int(ordem)):
                    alertas.append(
                        f"bloco_id {bid} ({obra}) é resposta sem pergunta/subpergunta pareada e foi removido pela trava contextual."
                    )
                    continue
            if bid not in validos:
                validos.append(bid)
        return validos

    def filtrar_nos(ids: Any) -> list[str]:
        if ids is None:
            return []
        if not isinstance(ids, list):
            alertas.append("Campo nos_citados inválido (esperado lista); referências ignoradas.")
            return []
        validos: list[str] = []
        for raw in ids:
            nid = _limpar_texto(raw, max_len=80)
            if not nid:
                continue
            row = con.execute("SELECT 1 FROM nos WHERE id = ?", (nid,)).fetchone()
            if row:
                if nid not in validos:
                    validos.append(nid)
            else:
                alertas.append(f"no_id inexistente removido pela trava anti-alucinação: {nid}")
        return validos

    raw_atomicas = bruto.get("afirmacoes_atomicas")
    if raw_atomicas is None:
        raw_atomicas = []
    elif not isinstance(raw_atomicas, list):
        alertas.append("Campo afirmacoes_atomicas inválido (esperado lista); ignorado pela auditoria.")
        raw_atomicas = []

    atomicas_limpas: list[dict[str, Any]] = []
    todos_blocos: list[str] = []
    alguma_sem_cobertura = False
    for idx, item in enumerate(raw_atomicas, start=1):
        if not isinstance(item, dict):
            alertas.append(f"Item #{idx} de afirmacoes_atomicas ignorado por formato inválido.")
            continue
        aid = _limpar_texto(item.get("id") or f"A{idx}", max_len=24) or f"A{idx}"
        ver = _limpar_texto(item.get("veredito") or "NAO_ABORDADO", max_len=40).upper()
        if ver not in VEREDITOS_VALIDOS:
            alertas.append(f"Veredito inválido em {aid} ({ver}); reclassificado como TENSAO.")
            ver = "TENSAO"
        conf = _limpar_texto(item.get("confianca") or "media", max_len=16).lower()
        if conf not in CONFIANCAS_VALIDAS:
            conf = "media"
        bcits = filtrar_blocos(item.get("blocos_citados"))
        ncits = filtrar_nos(item.get("nos_citados"))
        todos_blocos.extend(bcits)

        if ver in VEREDITOS_CATEGORICOS and not bcits:
            alertas.append(
                f"{aid} foi rebaixada de {ver} para NAO_ABORDADO por não citar nenhum bloco literal válido."
            )
            ver = "NAO_ABORDADO"
            conf = "baixa"

        if ver in ("NAO_ABORDADO", "COBERTURA_INSUFICIENTE") or not bcits:
            alguma_sem_cobertura = True

        nos_rel = []
        if ncits:
            ph = ",".join("?" * len(ncits))
            for r in con.execute(f"SELECT id, tipo, titulo FROM nos WHERE id IN ({ph})", ncits).fetchall():
                nos_rel.append({"id": r[0], "tipo": r[1], "titulo": r[2]})

        atomicas_limpas.append({
            "id": aid,
            "enunciado": _limpar_texto(item.get("enunciado"), max_len=800),
            "tipo": "analise_llm_aterrada",
            "veredito": ver,
            "confianca": conf,
            "explicacao": _limpar_texto(item.get("explicacao"), max_len=1600),
            "blocos_citados": bcits,
            "nos_citados": ncits,
            "nos_relacionados": nos_rel,
        })

    ver_geral = _limpar_texto(bruto.get("veredito_geral") or "NAO_ABORDADO", max_len=40).upper()
    if ver_geral not in VEREDITOS_VALIDOS:
        alertas.append(f"Veredito geral inválido ({ver_geral}); reclassificado como TENSAO.")
        ver_geral = "TENSAO"
    conf_geral = _limpar_texto(bruto.get("confianca") or "media", max_len=16).lower()
    if conf_geral not in CONFIANCAS_VALIDAS:
        conf_geral = "media"

    if ver_geral in VEREDITOS_CATEGORICOS and not todos_blocos:
        alertas.append(
            f"Veredito geral rebaixado de {ver_geral} para NAO_ABORDADO (ausência de citação literal válida)."
        )
        ver_geral = "NAO_ABORDADO"
        conf_geral = "baixa"

    cob_raw = bool(bruto.get("cobertura_completa"))
    cobertura_final = (
        cob_raw
        and bool(todos_blocos)
        and bool(atomicas_limpas)
        and not alguma_sem_cobertura
        and ver_geral not in ("NAO_ABORDADO", "COBERTURA_INSUFICIENTE")
    )
    if cob_raw and not cobertura_final:
        alertas.append(
            "cobertura_completa rebaixada para false por ausência de cobertura integral em todas as afirmações."
        )

    titulo = _limpar_texto(bruto.get("titulo"), max_len=240) or "Análise aterrada pela Codificação"
    form_caridosa = _limpar_texto(bruto.get("formulacao_caridosa"), max_len=1000) or None
    ressalva = _limpar_texto(bruto.get("ressalva_geral"), max_len=1200) or None

    return {
        "titulo": titulo,
        "formulacao_caridosa": form_caridosa,
        "veredito_geral": ver_geral,
        "confianca": conf_geral,
        "cobertura_completa": cobertura_final,
        "ressalva_geral": ressalva,
        "afirmacoes_atomicas": atomicas_limpas,
        "blocos_validos": list(dict.fromkeys(todos_blocos)),
        "alertas_auditoria": alertas,
    }


def analisar_com_llm(
    con: sqlite3.Connection,
    cfg: ConfigLLM,
    texto_usuario: str,
    contexto: dict[str, Any],
) -> dict[str, Any]:
    sistema, usuario = _montar_prompts(texto_usuario, contexto)
    resposta_txt = chamar_llm(cfg, sistema, usuario)
    try:
        bruto = _extrair_json(resposta_txt)
    except (ValueError, json.JSONDecodeError) as exc:
        raise ErroLLM(_sanitizar_segredos(str(exc), cfg.api_key)) from None
    validado = validar_resposta_llm(con, bruto)
    validado["provedor"] = cfg.provedor
    validado["modelo"] = cfg.modelo
    return validado
