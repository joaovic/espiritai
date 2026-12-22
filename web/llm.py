#!/usr/bin/env python3
"""Integração opcional com LLM aterrado + trava anti-alucinação (M-ANTI-ALUCINACAO).

Zero dependências externas (apenas urllib da biblioteca padrão Python).
Suporta:
  - OpenAI ou endpoints compatíveis (OpenRouter, Groq, DeepSeek, Ollama local)
    via ``OPENAI_API_KEY`` ou ``CRIVARIUM_LLM_BASE_URL`` + ``CRIVARIUM_LLM_MODEL``;
  - Anthropic Messages API via ``ANTHROPIC_API_KEY``;
  - Google Gemini API via ``GEMINI_API_KEY`` ou ``GOOGLE_API_KEY``.

Invariantes de segurança epistêmica (M-ANTI-ALUCINACAO):
  1. O modelo recebe apenas nós e blocos literais recuperados de ``build/crivarium.db``.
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
    "INCOMPATIVEL_DIRETO",
    "INCOMPATIVEL_DERIVADO",
    "TENSAO",
    "NAO_ABORDADO",
    "FORA_DO_ESCOPO",
}
VEREDITOS_CATEGORICOS = {"COMPATIVEL", "INCOMPATIVEL_DIRETO", "INCOMPATIVEL_DERIVADO"}
CONFIANCAS_VALIDAS = {"alta", "media", "baixa"}

JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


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


def detectar_config_llm(env: dict[str, str] | None = None) -> ConfigLLM | None:
    e = env if env is not None else os.environ
    forzado = (e.get("CRIVARIUM_LLM_PROVIDER") or "").strip().lower()
    timeout_raw = (e.get("CRIVARIUM_LLM_TIMEOUT") or "45").strip()
    try:
        timeout_s = max(5, min(120, int(timeout_raw)))
    except ValueError:
        timeout_s = 45

    openai_key = (e.get("CRIVARIUM_LLM_API_KEY") or e.get("OPENAI_API_KEY") or "").strip()
    base_url = (e.get("CRIVARIUM_LLM_BASE_URL") or "").strip()
    anthropic_key = (e.get("ANTHROPIC_API_KEY") or "").strip()
    gemini_key = (e.get("GEMINI_API_KEY") or e.get("GOOGLE_API_KEY") or "").strip()
    modelo_env = (e.get("CRIVARIUM_LLM_MODEL") or "").strip()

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
                modelo=modelo_env or "gemini-2.5-flash",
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
                "Nenhum LLM configurado. O Crivarium funciona normalmente em modo local "
                "(casos auditados V01–V08 + triagem FTS5 e grafo). Para habilitar análise "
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
    bruto = texto.strip()
    m = JSON_BLOCK_RE.search(bruto)
    if m:
        bruto = m.group(1)
    else:
        i = bruto.find("{")
        j = bruto.rfind("}")
        if i != -1 and j > i:
            bruto = bruto[i: j + 1]
    obj = json.loads(bruto)
    if not isinstance(obj, dict):
        raise ValueError("Resposta do LLM não é um objeto JSON.")
    return obj


def _montar_prompts(texto_usuario: str, contexto: dict[str, Any]) -> tuple[str, str]:
    sistema = (
        "Você é o motor racional do Crivarium. Avalie a coerência da entrada do usuário "
        "EXCLUSIVAMENTE com base nas evidências fornecidas abaixo (Pentateuco Espírita, Nível 1). "
        "Regras obrigatórias:\n"
        "1. NUNCA invente IDs de bloco (bloco_id) ou IDs de nó (no_id). Use apenas os IDs listados no contexto.\n"
        "2. Nunca interprete uma resposta isolada sem considerar sua pergunta original.\n"
        "3. Se as evidências não forem suficientes para julgar, use NAO_ABORDADO ou TENSAO.\n"
        "4. Separe a entrada em afirmações atômicas (A1, A2, ...).\n"
        "5. Responda SOMENTE com um objeto JSON válido no formato:\n"
        "{\n"
        '  "titulo": "síntese curta em pt-BR",\n'
        '  "formulacao_caridosa": "reformulação fiel e clara da entrada",\n'
        '  "veredito_geral": "COMPATIVEL|INCOMPATIVEL_DIRETO|INCOMPATIVEL_DERIVADO|TENSAO|NAO_ABORDADO|FORA_DO_ESCOPO",\n'
        '  "confianca": "alta|media|baixa",\n'
        '  "cobertura_completa": false,\n'
        '  "ressalva_geral": "limites ou nuances importantes",\n'
        '  "afirmacoes_atomicas": [\n'
        "    {\n"
        '      "id": "A1",\n'
        '      "enunciado": "afirmação atômica avaliada",\n'
        '      "veredito": "COMPATIVEL|INCOMPATIVEL_DIRETO|INCOMPATIVEL_DERIVADO|TENSAO|NAO_ABORDADO|FORA_DO_ESCOPO",\n'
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
            vistos_bl.add(bid)
            perg = bl.get("pergunta_questao")
            txt = (bl.get("texto") or "").strip()
            if len(txt) > 550:
                txt = txt[:550] + "…"
            if perg and bl.get("tipo") != "pergunta":
                linhas.append(f"- {bid} ({bl.get('obra')} · {bl.get('tipo')})\n  Pergunta: {perg}\n  Texto: {txt}")
            else:
                linhas.append(f"- {bid} ({bl.get('obra')} · {bl.get('tipo')}): {txt}")
            if len(vistos_bl) >= 14:
                break

    return sistema, "\n".join(linhas)


def _chamar_http_json(url: str, payload: dict[str, Any], headers: dict[str, str], timeout_s: int) -> dict[str, Any]:
    dados = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=dados, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        return json.loads(resp.read().decode("utf-8"))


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
        res = _chamar_http_json(f"{cfg.base_url}/chat/completions", payload, headers, cfg.timeout_s)
        return str(res["choices"][0]["message"]["content"])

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
        res = _chamar_http_json(f"{cfg.base_url}/v1/messages", payload, headers, cfg.timeout_s)
        partes = [p.get("text", "") for p in res.get("content") or [] if p.get("type") == "text"]
        return "\n".join(partes)

    if cfg.provedor == "gemini":
        url = f"{cfg.base_url}/v1beta/models/{cfg.modelo}:generateContent?key={cfg.api_key}"
        payload = {
            "systemInstruction": {"parts": [{"text": sistema}]},
            "contents": [{"role": "user", "parts": [{"text": usuario}]}],
            "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
        }
        res = _chamar_http_json(url, payload, {"Content-Type": "application/json"}, cfg.timeout_s)
        cands = res.get("candidates") or []
        return str(cands[0]["content"]["parts"][0]["text"])

    raise ValueError(f"Provedor LLM desconhecido: {cfg.provedor}")


def validar_resposta_llm(con: sqlite3.Connection, bruto: dict[str, Any]) -> dict[str, Any]:
    """Aplica trava anti-alucinação estrita validando cada ID contra build/crivarium.db."""
    alertas: list[str] = []

    def filtrar_blocos(ids: Any) -> list[str]:
        if not isinstance(ids, list):
            return []
        validos: list[str] = []
        for raw in ids:
            bid = str(raw).strip()
            if not bid:
                continue
            row = con.execute("SELECT 1 FROM blocos WHERE id = ?", (bid,)).fetchone()
            if row:
                if bid not in validos:
                    validos.append(bid)
            else:
                alertas.append(f"bloco_id inexistente removido pela trava anti-alucinação: {bid}")
        return validos

    def filtrar_nos(ids: Any) -> list[str]:
        if not isinstance(ids, list):
            return []
        validos: list[str] = []
        for raw in ids:
            nid = str(raw).strip()
            if not nid:
                continue
            row = con.execute("SELECT 1 FROM nos WHERE id = ?", (nid,)).fetchone()
            if row:
                if nid not in validos:
                    validos.append(nid)
            else:
                alertas.append(f"no_id inexistente removido pela trava anti-alucinação: {nid}")
        return validos

    atomicas_limpas: list[dict[str, Any]] = []
    todos_blocos: list[str] = []
    for idx, item in enumerate(bruto.get("afirmacoes_atomicas") or [], start=1):
        if not isinstance(item, dict):
            continue
        aid = str(item.get("id") or f"A{idx}").strip()
        ver = str(item.get("veredito") or "NAO_ABORDADO").strip().upper()
        if ver not in VEREDITOS_VALIDOS:
            alertas.append(f"Veredito inválido em {aid} ({ver}); reclassificado como TENSAO.")
            ver = "TENSAO"
        conf = str(item.get("confianca") or "media").strip().lower()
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

        nos_rel = []
        if ncits:
            ph = ",".join("?" * len(ncits))
            for r in con.execute(f"SELECT id, tipo, titulo FROM nos WHERE id IN ({ph})", ncits).fetchall():
                nos_rel.append(dict(r))

        atomicas_limpas.append({
            "id": aid,
            "enunciado": str(item.get("enunciado") or "").strip(),
            "tipo": "analise_llm_aterrada",
            "veredito": ver,
            "confianca": conf,
            "explicacao": str(item.get("explicacao") or "").strip(),
            "blocos_citados": bcits,
            "nos_citados": ncits,
            "nos_relacionados": nos_rel,
        })

    ver_geral = str(bruto.get("veredito_geral") or "NAO_ABORDADO").strip().upper()
    if ver_geral not in VEREDITOS_VALIDOS:
        alertas.append(f"Veredito geral inválido ({ver_geral}); reclassificado como TENSAO.")
        ver_geral = "TENSAO"
    conf_geral = str(bruto.get("confianca") or "media").strip().lower()
    if conf_geral not in CONFIANCAS_VALIDAS:
        conf_geral = "media"

    if ver_geral in VEREDITOS_CATEGORICOS and not todos_blocos:
        alertas.append(
            f"Veredito geral rebaixado de {ver_geral} para NAO_ABORDADO (ausência de citação literal válida)."
        )
        ver_geral = "NAO_ABORDADO"
        conf_geral = "baixa"

    return {
        "titulo": str(bruto.get("titulo") or "Análise aterrada pela Codificação").strip(),
        "formulacao_caridosa": (str(bruto.get("formulacao_caridosa")).strip() if bruto.get("formulacao_caridosa") else None),
        "veredito_geral": ver_geral,
        "confianca": conf_geral,
        "cobertura_completa": bool(bruto.get("cobertura_completa")) and bool(todos_blocos),
        "ressalva_geral": (str(bruto.get("ressalva_geral")).strip() if bruto.get("ressalva_geral") else None),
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
    bruto = _extrair_json(resposta_txt)
    validado = validar_resposta_llm(con, bruto)
    validado["provedor"] = cfg.provedor
    validado["modelo"] = cfg.modelo
    return validado
