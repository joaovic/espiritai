#!/usr/bin/env python3
"""Serviços de consulta, grafo e triagem racional (Passar pelo Crivo) do EspiritAI.

Lê exclusivamente o artefato compilado `build/espiritai.db` em modo somente leitura
e reaproveita diretamente as rotinas de `ferramentas/buscar.py`, preservando todas
as garantias de transparência e integridade contextual:
  - nenhuma resposta é exibida sem a pergunta/subpergunta original;
  - busca lexical / triagem local é claramente distinguida de parecer auditado (Camada 5);
  - nenhuma citação ou veredito é inventado fora da base compilada.
"""

from __future__ import annotations

import json
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parent.parent
FERRAMENTAS_DIR = RAIZ / "ferramentas"
if str(FERRAMENTAS_DIR) not in sys.path:
    sys.path.insert(0, str(FERRAMENTAS_DIR))

import buscar as b  # noqa: E402
from web import llm as llm_mod  # noqa: E402

SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?;])\s+|\n+")
NODE_REF_RE = re.compile(r"\b(?:PR|P|C|T|M|E|O|D|R)-[A-Z0-9-]+|\b(?:T[0-9]+[A-Z]?|M[0-9]+|E[0-9]+|O[0-9]+|D[0-9]+|R[0-9]+[A-Z]?)\b")

CAMADA_PARA_TIPOS = {
    "principios": {"Principio"},
    "conceitos": {"Conceito"},
    "proposicoes": {"Proposicao"},
    "teoremas": {"Teorema"},
    "meta": {"Meta"},
    "axiomas": {"Axioma", "Premissa", "Definicao"},
}

ORDEM_OBRAS = {
    "LE": 1,
    "LM": 2,
    "ESE": 3,
    "CI": 4,
    "AG": 5,
    "OP": 6,
    "QEE": 7,
    **{f"RE-{ano}": 8 + idx for idx, ano in enumerate(range(1858, 1870))},
    "ACL": 20,
}


def _obras_ordenadas(con: sqlite3.Connection) -> list[str]:
    codigos = [r[0] for r in con.execute("SELECT codigo FROM obras").fetchall()]
    codigos.sort(key=lambda c: (ORDEM_OBRAS.get(c, 99), c))
    return codigos


def _carregar_mapa_obras(con: sqlite3.Connection) -> dict[str, dict[str, Any]]:
    rows = con.execute("SELECT * FROM obras").fetchall()
    mapa: dict[str, dict[str, Any]] = {}
    for r in rows:
        d = dict(r)
        try:
            extra = json.loads(d.pop("dados_json") or "{}")
        except json.JSONDecodeError:
            extra = {}
        d["meta"] = extra
        mapa[d["codigo"]] = d
    return mapa


def _enriquecer_bloco_resumo(
    con: sqlite3.Connection,
    mapa_obras: dict[str, dict[str, Any]],
    bloco_dict: dict[str, Any],
) -> dict[str, Any]:
    out = dict(bloco_dict)
    obra_cod = out.get("obra")
    if not obra_cod and out.get("unidade_id"):
        obra_cod = out["unidade_id"].split("-")[0]
        out["obra"] = obra_cod
    obra = mapa_obras.get(obra_cod or "")
    if obra:
        out["obra_titulo"] = obra["titulo"]
        out["traducao"] = obra.get("traducao")
        out["editora"] = obra.get("editora")
        out["nivel"] = obra.get("nivel", 1)
    if out.get("unidade_id"):
        if "capitulo" not in out or "capitulo_titulo" not in out or "parte" not in out:
            u = con.execute(
                "SELECT parte, parte_titulo, capitulo, capitulo_titulo, secao, questao, titulo FROM unidades WHERE id = ?",
                (out["unidade_id"],),
            ).fetchone()
            if u:
                for k in ("parte", "parte_titulo", "capitulo", "capitulo_titulo", "secao", "questao"):
                    if out.get(k) is None:
                        out[k] = u[k]
                if not out.get("unidade_titulo"):
                    out["unidade_titulo"] = u["titulo"]
    if "pergunta_questao" not in out and out.get("unidade_id") and out.get("ordem") is not None:
        out["pergunta_questao"] = b.pergunta_do_bloco(con, out["unidade_id"], int(out["ordem"]))
    return out


def obter_resumo_base(con: sqlite3.Connection) -> dict[str, Any]:
    meta = dict(con.execute("SELECT chave, valor FROM meta_build").fetchall())
    por_tipo = {
        r["tipo"]: r["qtd"]
        for r in con.execute("SELECT tipo, COUNT(*) AS qtd FROM nos GROUP BY tipo ORDER BY tipo").fetchall()
    }
    por_status = {
        r["status"]: r["qtd"]
        for r in con.execute("SELECT status, COUNT(*) AS qtd FROM nos GROUP BY status ORDER BY status").fetchall()
    }
    por_obra = {
        r["obra"]: r["qtd"]
        for r in con.execute("SELECT obra, COUNT(*) AS qtd FROM blocos GROUP BY obra").fetchall()
    }
    vereditos = {
        r["veredito_geral"]: r["qtd"]
        for r in con.execute("SELECT veredito_geral, COUNT(*) AS qtd FROM verificacoes GROUP BY veredito_geral").fetchall()
    }
    return {
        "status": "ok",
        "meta": meta,
        "por_tipo": por_tipo,
        "por_status": por_status,
        "blocos_por_obra": por_obra,
        "vereditos": vereditos,
        "obras": listar_obras(con),
    }


def listar_obras(con: sqlite3.Connection) -> list[dict[str, Any]]:
    mapa = _carregar_mapa_obras(con)
    unidades_cnt = dict(con.execute("SELECT obra, COUNT(*) FROM unidades GROUP BY obra").fetchall())
    blocos_cnt = dict(con.execute("SELECT obra, COUNT(*) FROM blocos GROUP BY obra").fetchall())
    nos_cnt = dict(
        con.execute(
            """
            SELECT b.obra, COUNT(DISTINCT a.origem)
            FROM arestas a
            JOIN blocos b ON b.id = a.destino
            WHERE a.tipo = 'cita_bloco'
            GROUP BY b.obra
            """
        ).fetchall()
    )
    resultado = []
    for codigo, obra in mapa.items():
        meta = obra.get("meta") or {}
        resultado.append({
            "codigo": codigo,
            "titulo": obra["titulo"],
            "autor": obra.get("autor"),
            "traducao": obra.get("traducao"),
            "editora": obra.get("editora"),
            "edicao_base": meta.get("edicao_base") or meta.get("edicao"),
            "nivel": obra.get("nivel", 1),
            "pdf_sha256": obra.get("pdf_sha256"),
            "unidades": unidades_cnt.get(codigo, 0),
            "blocos": blocos_cnt.get(codigo, 0),
            "nos_citantes": nos_cnt.get(codigo, 0),
        })
    resultado.sort(key=lambda x: (ORDEM_OBRAS.get(x["codigo"], 99), x["codigo"]))
    return resultado


def listar_nos(
    con: sqlite3.Connection,
    tipo: str | None = None,
    status: str | None = None,
    q: str | None = None,
    incluir_revogados: bool = False,
    limite: int = 120,
) -> dict[str, Any]:
    filtros = []
    params: list[Any] = []
    if not incluir_revogados and not status:
        filtros.append("status != 'revogado'")
    if tipo:
        filtros.append("tipo = ?")
        params.append(tipo)
    if status:
        filtros.append("status = ?")
        params.append(status)
    where_sql = ("WHERE " + " AND ".join(filtros)) if filtros else ""
    sql = f"""
        SELECT id, tipo, status, scope, nivel_autoridade, titulo, enunciado, voz, modalidade, polaridade
        FROM nos
        {where_sql}
        ORDER BY
            CASE tipo
                WHEN 'Meta' THEN 1
                WHEN 'Principio' THEN 2
                WHEN 'Conceito' THEN 3
                WHEN 'Teorema' THEN 4
                WHEN 'Proposicao' THEN 5
                ELSE 6
            END,
            id
    """
    rows = [dict(r) for r in con.execute(sql, params).fetchall()]
    if q and q.strip():
        qn = b.sem_acento(q.strip())
        termos = [b.sem_acento(t) for t in b.extrair_termos(q)]
        rows = [
            r for r in rows
            if qn in b.sem_acento(f"{r['id']} {r['titulo']} {r.get('enunciado') or ''}")
            or (termos and all(t in b.sem_acento(f"{r['id']} {r['titulo']} {r.get('enunciado') or ''}") for t in termos))
        ]
    total = len(rows)
    return {"total": total, "nos": rows[:limite]}


def inspecionar_no_completo(con: sqlite3.Connection, no_id: str) -> dict[str, Any] | None:
    res = b.inspecionar_no(con, no_id)
    if not res:
        return None
    mapa_obras = _carregar_mapa_obras(con)
    nos_info = {
        r["id"]: {"tipo": r["tipo"], "status": r["status"], "titulo": r["titulo"], "enunciado": r["enunciado"]}
        for r in con.execute("SELECT id, tipo, status, titulo, enunciado FROM nos").fetchall()
    }
    saidas = []
    for a in res["saidas"]:
        item = dict(a)
        if a["destino_camada"] == "no" and a["destino"] in nos_info:
            info = nos_info[a["destino"]]
            item["destino_tipo"] = info["tipo"]
            item["destino_status"] = info["status"]
            item["destino_titulo"] = info["titulo"]
            item["destino_enunciado"] = info["enunciado"]
        saidas.append(item)

    entradas = []
    for a in res["entradas"]:
        item = dict(a)
        if a["origem"] in nos_info:
            info = nos_info[a["origem"]]
            item["origem_tipo"] = info["tipo"]
            item["origem_status"] = info["status"]
            item["origem_titulo"] = info["titulo"]
            item["origem_enunciado"] = info["enunciado"]
        entradas.append(item)

    blocos_enriq = []
    for bl in res["blocos_literais"]:
        row_ord = con.execute("SELECT obra, ordem FROM blocos WHERE id = ?", (bl["id"],)).fetchone()
        bd = dict(bl)
        if row_ord:
            bd["obra"] = row_ord["obra"]
            bd["ordem"] = row_ord["ordem"]
        blocos_enriq.append(_enriquecer_bloco_resumo(con, mapa_obras, bd))

    verifs = [
        dict(r)
        for r in con.execute(
            """
            SELECT DISTINCT v.id, v.titulo, v.veredito_geral, v.cobertura_completa
            FROM verificacao_nos vn
            JOIN verificacoes v ON v.id = vn.verificacao_id
            WHERE vn.no_id = ?
            ORDER BY v.id
            """,
            (no_id,),
        ).fetchall()
    ]

    res["saidas"] = saidas
    res["entradas"] = entradas
    res["blocos_literais"] = blocos_enriq
    res["verificacoes_que_citam"] = verifs
    return res


def inspecionar_bloco_completo(con: sqlite3.Connection, bloco_id: str) -> dict[str, Any] | None:
    res = b.inspecionar_bloco(con, bloco_id)
    if not res:
        return None
    mapa_obras = _carregar_mapa_obras(con)
    obra = mapa_obras.get(res["unidade"]["obra"])
    unidade = dict(res["unidade"])
    if obra:
        unidade["obra_titulo"] = obra["titulo"]
        unidade["traducao"] = obra.get("traducao")
        unidade["editora"] = obra.get("editora")
        unidade["nivel"] = obra.get("nivel", 1)
    unidade["paginas_pdf"] = json.loads(unidade.pop("paginas_json") or "[]")
    bloco = dict(res["bloco"])
    bloco["paginas_pdf"] = json.loads(bloco.pop("paginas_json") or "[]")
    res["unidade"] = unidade
    res["bloco"] = bloco
    return res


def _extrair_secao_md(corpo_md: str, prefixo_titulo: str) -> str | None:
    padrao = re.compile(rf"^##\s+.*{re.escape(prefixo_titulo)}.*$", re.IGNORECASE | re.MULTILINE)
    m = padrao.search(corpo_md)
    if not m:
        return None
    inicio = m.end()
    m_prox = re.search(r"^##\s+", corpo_md[inicio:], re.MULTILINE)
    trecho = corpo_md[inicio: inicio + m_prox.start()] if m_prox else corpo_md[inicio:]
    return trecho.strip() or None


def _fronteira_padrao(
    obras_consultadas: list[str] | None = None,
    con: sqlite3.Connection | None = None,
) -> dict[str, Any]:
    if obras_consultadas:
        obras = list(obras_consultadas)
    elif con is not None:
        obras = _obras_ordenadas(con)
    else:
        obras = list(ORDEM_OBRAS.keys())
    obras_n2 = [o for o in obras if o == "ACL"]
    obras_n1 = [o for o in obras if o not in obras_n2]
    return {
        "nivel_1": {
            "titulo": "Nível 1 · Allan Kardec (Codificação e Apoio)",
            "status": "Ativo",
            "obras_consultadas": obras_n1,
            "descricao": (
                "Núcleo normativo primário no Pentateuco (LE, LM, ESE, CI e AG) e obras de "
                "apoio histórico do Codificador (OP, QEE e Revista Espírita 1858–1869) "
                "compilados em build/espiritai.db com citações literais auditáveis."
            ),
        },
        "nivel_2": {
            "titulo": "Nível 2 · Obras complementares",
            "status": "Ativo" if obras_n2 else "Fora do crivo",
            "obras_consultadas": obras_n2,
            "descricao": (
                "Inclui A Caminho da Luz (ACL, Emmanuel / Chico Xavier) como obra complementar "
                "subordinada à hierarquia de fontes (M-HIERARQUIA): detalha hipóteses espirituais "
                "e históricas sem revogar o núcleo normativo de Allan Kardec."
                if obras_n2
                else (
                    "Obras complementares posteriores (ex.: Emmanuel e André Luiz / Chico Xavier) "
                    "não foram consultadas nesta avaliação e não revogam o núcleo de Nível 1."
                )
            ),
        },
    }


def listar_verificacoes(con: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = con.execute(
        """
        SELECT v.id, v.titulo, v.data, v.veredito_geral, v.confianca,
               v.cobertura_completa, v.afirmacao_original, v.formulacao_caridosa,
               v.base_consultada_json, v.obras_faltantes_json,
               (SELECT COUNT(*) FROM afirmacoes_atomicas a WHERE a.verificacao_id = v.id) AS total_atomicas
        FROM verificacoes v
        ORDER BY v.id
        """
    ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["cobertura_completa"] = bool(d["cobertura_completa"])
        d["base_consultada"] = json.loads(d.pop("base_consultada_json") or "[]")
        d["obras_faltantes_relevantes"] = json.loads(d.pop("obras_faltantes_json") or "[]")
        out.append(d)
    return out


def obter_verificacao(con: sqlite3.Connection, vid: str) -> dict[str, Any] | None:
    r = con.execute("SELECT * FROM verificacoes WHERE id = ?", (vid,)).fetchone()
    if not r:
        return None
    mapa_obras = _carregar_mapa_obras(con)
    d = dict(r)
    dados = json.loads(d.pop("dados_json") or "{}")
    d["cobertura_completa"] = bool(d["cobertura_completa"])
    d["base_consultada"] = json.loads(d.pop("base_consultada_json") or "[]")
    d["obras_faltantes_relevantes"] = json.loads(d.pop("obras_faltantes_json") or "[]")
    d["conceitos_envolvidos"] = dados.get("conceitos_envolvidos") or []

    # Extrair explicação resumida por afirmação atômica (A1, A2...) do corpo markdown
    notas_atomicas: dict[str, str] = {}
    for linha in d["corpo_md"].splitlines():
        m = re.match(r"^\s*-\s+\*\*(A\d+)[^*]*:\*\*\s*(.+)$", linha)
        if m:
            notas_atomicas[m.group(1)] = re.sub(r"\s*→\s*`[A-Z_]+`.*$", "", m.group(2)).strip()

    atomicas = []
    todos_blocos: list[str] = []
    todos_nos: list[str] = []
    rows_a = con.execute(
        "SELECT * FROM afirmacoes_atomicas WHERE verificacao_id = ? ORDER BY id",
        (vid,),
    ).fetchall()
    for ra in rows_a:
        bcits = json.loads(ra["blocos_citados_json"] or "[]")
        ncits = json.loads(ra["nos_citados_json"] or "[]")
        todos_blocos.extend(bcits)
        todos_nos.extend(ncits)

        # Nós de conhecimento que citam esses mesmos blocos (enriquece chips de princípios/proposições)
        nos_relacionados: list[dict[str, Any]] = []
        if bcits:
            ph = ",".join("?" * len(bcits))
            for nr in con.execute(
                f"""
                SELECT DISTINCT n.id, n.tipo, n.titulo
                FROM arestas a
                JOIN nos n ON n.id = a.origem
                WHERE a.tipo = 'cita_bloco' AND a.destino IN ({ph})
                  AND n.status != 'revogado'
                ORDER BY CASE n.tipo WHEN 'Principio' THEN 1 WHEN 'Proposicao' THEN 2 WHEN 'Conceito' THEN 3 ELSE 4 END, n.id
                LIMIT 8
                """,
                bcits,
            ).fetchall():
                nos_relacionados.append(dict(nr))
        atomicas.append({
            "id": ra["atom_id"],
            "enunciado": ra["enunciado"],
            "tipo": ra["tipo"],
            "veredito": ra["veredito"],
            "confianca": ra["confianca"],
            "explicacao": notas_atomicas.get(ra["atom_id"]),
            "blocos_citados": bcits,
            "nos_citados": ncits,
            "nos_relacionados": nos_relacionados,
        })

    # Bloco inicial sugerido: prioriza a unidade mais citada entre as afirmações atômicas
    # (mantendo a ordem de aparição em caso de empate), para abrir o contexto mais rico.
    bloco_destaque = None
    if todos_blocos:
        contagem_unidade: dict[str, int] = {}
        unidade_do_bloco: dict[str, str] = {}
        for bid in list(dict.fromkeys(todos_blocos)):
            u_row = con.execute("SELECT unidade_id FROM blocos WHERE id = ?", (bid,)).fetchone()
            if u_row:
                uid = u_row["unidade_id"]
                unidade_do_bloco[bid] = uid
                contagem_unidade[uid] = contagem_unidade.get(uid, 0) + 1
        if unidade_do_bloco:
            melhor_uid = max(contagem_unidade, key=lambda uid: contagem_unidade[uid])
            candidatos_u = [bid for bid in todos_blocos if unidade_do_bloco.get(bid) == melhor_uid]
            nao_perg = None
            for bid in candidatos_u:
                t_row = con.execute("SELECT tipo FROM blocos WHERE id = ?", (bid,)).fetchone()
                if t_row and t_row["tipo"] not in ("pergunta", "subpergunta"):
                    nao_perg = bid
                    break
            bloco_destaque = nao_perg or (candidatos_u[0] if candidatos_u else todos_blocos[0])
        else:
            bloco_destaque = todos_blocos[0]

    fronteira_md = _extrair_secao_md(d["corpo_md"], "Fronteira") or _extrair_secao_md(d["corpo_md"], "Ressalva")
    fronteira = _fronteira_padrao(d["base_consultada"], con=con)
    if fronteira_md:
        fronteira["nota_caso_md"] = fronteira_md

    # Blocos citados resumidos com pergunta original
    blocos_resumo = []
    for bid in list(dict.fromkeys(todos_blocos))[:12]:
        br = con.execute(
            "SELECT id, unidade_id, obra, ordem, tipo, texto FROM blocos WHERE id = ?",
            (bid,),
        ).fetchone()
        if br:
            blocos_resumo.append(_enriquecer_bloco_resumo(con, mapa_obras, dict(br)))

    d["afirmacoes_atomicas"] = atomicas
    d["bloco_destaque"] = bloco_destaque
    d["blocos_resumo"] = blocos_resumo
    d["nos_relacionados_ids"] = list(dict.fromkeys(todos_nos))
    d["fronteira_fontes"] = fronteira
    return d


def buscar_avancada(
    con: sqlite3.Connection,
    consulta: str,
    obra: str | None = None,
    voz: str | None = None,
    camada: str | None = None,
    limite: int = 12,
    incluir_revogados: bool = False,
) -> dict[str, Any]:
    mapa_obras = _carregar_mapa_obras(con)
    obra_norm = obra.upper().strip() if obra and obra.strip() and obra.upper() != "TODAS" else None
    voz_norm = voz.lower().strip() if voz and voz.strip() and voz.lower() != "todas" else None
    camada_norm = camada.lower().strip() if camada and camada.strip() and camada.lower() != "todas" else None

    if not consulta.strip():
        return {
            "consulta": "",
            "termos": [],
            "aviso_ferramenta": "Busca lexical e por grafo — para análise lógica com veredito, use a aba Passar pelo Crivo.",
            "incompativeis_conhecidas": [],
            "nos": [],
            "nos_expandidos_por_grafo": [],
            "verificacoes": listar_verificacoes(con),
            "blocos_relacionados_grafo": [],
            "blocos_busca_direta": [],
        }

    res = b.buscar_texto(
        con,
        consulta,
        limite_nos=limite,
        limite_blocos=0 if obra_norm == "RE" else limite,
        obra=None if obra_norm == "RE" else obra_norm,
        voz=voz_norm,
        incluir_revogados=incluir_revogados,
    )

    if obra_norm == "RE":
        filtros_re = ["b.obra LIKE 'RE-%'"]
        extra_re: list[Any] = []
        if voz_norm:
            filtros_re.append("b.tipo = ?")
            extra_re.append(voz_norm)
        sql_re = f"""
            SELECT b.id, b.unidade_id, b.obra, b.ordem, b.tipo, u.questao, u.parte, u.capitulo, u.secao,
                   snippet(fts_blocos, 5, '«', '»', '…', 24) AS trecho,
                   b.texto,
                   bm25(fts_blocos, 0, 0, 0, 0, 2.0, 1.0) AS score
            FROM fts_blocos
            JOIN blocos b ON b.id = fts_blocos.bloco_id
            JOIN unidades u ON u.id = b.unidade_id
            WHERE fts_blocos MATCH ? AND {" AND ".join(filtros_re)}
            ORDER BY score
            LIMIT ?
        """
        re_raw, modo_re = b.consultar_fts(con, sql_re, consulta, tuple(extra_re), limite, permitir_or=False)
        re_rows = []
        for r in re_raw:
            d = dict(r)
            d["pergunta_questao"] = b.pergunta_do_bloco(con, d["unidade_id"], d["ordem"])
            d["modo_busca"] = modo_re
            re_rows.append(d)
        res["blocos_busca_direta"] = re_rows
        res["blocos_relacionados_grafo"] = []

    # Se filtro de camada foi aplicado
    if camada_norm == "texto":
        res["nos"] = []
        res["nos_expandidos_por_grafo"] = []
        res["nos_expandidos_por_conceito"] = []
    elif camada_norm in CAMADA_PARA_TIPOS:
        tipos_ok = CAMADA_PARA_TIPOS[camada_norm]
        res["nos"] = [n for n in res["nos"] if n["tipo"] in tipos_ok]
        res["nos_expandidos_por_grafo"] = [n for n in res["nos_expandidos_por_grafo"] if n["tipo"] in tipos_ok]
        res["nos_expandidos_por_conceito"] = res["nos_expandidos_por_grafo"]

    # Enriquecer blocos com obra_titulo, tradução e contexto
    res["blocos_busca_direta"] = [
        _enriquecer_bloco_resumo(con, mapa_obras, bl) for bl in res["blocos_busca_direta"]
    ]
    res["blocos_relacionados_grafo"] = [
        _enriquecer_bloco_resumo(con, mapa_obras, bl) for bl in res["blocos_relacionados_grafo"]
    ]
    res["blocos"] = res["blocos_busca_direta"]
    res["blocos_expandidos_por_conceito"] = res["blocos_relacionados_grafo"]

    # Enriquecer teses incompatíveis com bloco sugerido de suporte
    ics = []
    for ic in res["incompativeis_conhecidas"]:
        item = dict(ic)
        refs = re.findall(r"\bP-[A-Z0-9-]+\b", ic.get("nota") or "")
        bloco_sup = None
        if refs:
            r_bl = con.execute(
                "SELECT destino FROM arestas WHERE origem = ? AND tipo = 'cita_bloco' LIMIT 1",
                (refs[0],),
            ).fetchone()
            if r_bl:
                bloco_sup = r_bl["destino"]
        if not bloco_sup:
            r_bl = con.execute(
                """
                SELECT a2.destino
                FROM arestas a1
                JOIN arestas a2 ON a2.origem = a1.destino AND a2.tipo = 'cita_bloco'
                WHERE a1.origem = ? AND a1.tipo = 'suporte'
                LIMIT 1
                """,
                (ic["principio_id"],),
            ).fetchone()
            if r_bl:
                bloco_sup = r_bl["destino"]
        item["proposicoes_ref"] = refs
        item["bloco_suporte"] = bloco_sup
        ics.append(item)
    res["incompativeis_conhecidas"] = ics
    res["filtros"] = {"obra": obra_norm, "voz": voz_norm, "camada": camada_norm}
    return res


def obter_grafo(
    con: sqlite3.Connection,
    foco: str | None = None,
    profundidade: int = 1,
    incluir_revogados: bool = False,
    tipos: set[str] | None = None,
) -> dict[str, Any]:
    prof = max(1, min(3, int(profundidade)))
    status_sql = "" if incluir_revogados else "WHERE status != 'revogado'"
    todos_nos = {
        r["id"]: dict(r)
        for r in con.execute(
            f"SELECT id, tipo, status, scope, nivel_autoridade AS nivel, titulo, enunciado FROM nos {status_sql}"
        ).fetchall()
    }
    todas_arestas = [
        dict(r)
        for r in con.execute(
            "SELECT origem, destino, tipo, nota FROM arestas WHERE destino_camada = 'no'"
        ).fetchall()
        if r["origem"] in todos_nos and r["destino"] in todos_nos
    ]

    if foco and foco in todos_nos:
        visitados = {foco}
        fronteira = {foco}
        for _ in range(prof):
            prox = set()
            for a in todas_arestas:
                if a["origem"] in fronteira and a["destino"] not in visitados:
                    prox.add(a["destino"])
                if a["destino"] in fronteira and a["origem"] not in visitados:
                    prox.add(a["origem"])
            visitados |= prox
            fronteira = prox
        nos_sel = [n for nid, n in todos_nos.items() if nid in visitados]
        if tipos:
            nos_sel = [n for n in nos_sel if n["id"] == foco or n["tipo"] in tipos]
        ids_sel = {n["id"] for n in nos_sel}
        arestas_sel = [a for a in todas_arestas if a["origem"] in ids_sel and a["destino"] in ids_sel]
    else:
        nos_sel = list(todos_nos.values())
        if tipos:
            nos_sel = [n for n in nos_sel if n["tipo"] in tipos]
        ids_sel = {n["id"] for n in nos_sel}
        arestas_sel = [a for a in todas_arestas if a["origem"] in ids_sel and a["destino"] in ids_sel]

    # Teses incompatíveis dos princípios presentes
    ids_pr = [n["id"] for n in nos_sel if n["tipo"] == "Principio"]
    incompativeis: dict[str, list[dict[str, Any]]] = {}
    if ids_pr:
        ph = ",".join("?" * len(ids_pr))
        for r in con.execute(
            f"SELECT principio_id, tese, tipo_incompatibilidade, nota FROM principios_incompativeis WHERE principio_id IN ({ph})",
            ids_pr,
        ).fetchall():
            incompativeis.setdefault(r["principio_id"], []).append(dict(r))

    # Blocos citados por nó (contagem)
    blocos_cnt = dict(
        con.execute("SELECT origem, COUNT(*) FROM arestas WHERE tipo = 'cita_bloco' GROUP BY origem").fetchall()
    )
    for n in nos_sel:
        n["qtd_blocos"] = blocos_cnt.get(n["id"], 0)
        n["qtd_incompativeis"] = len(incompativeis.get(n["id"], []))

    nos_sel.sort(key=lambda x: (x["tipo"], x["id"]))
    return {
        "foco": foco if foco in todos_nos else None,
        "profundidade": prof,
        "total_nos_base": len(todos_nos),
        "total_arestas_base": len(todas_arestas),
        "nos": nos_sel,
        "arestas": arestas_sel,
        "incompativeis_por_principio": incompativeis,
    }


def _casar_verificacao_existente(con: sqlite3.Connection, texto: str) -> dict[str, Any] | None:
    """Identifica correspondência forte com um caso auditado da Camada 5 (V01–V20)."""
    txt_norm = b.sem_acento(texto).strip()
    termos_in = {b.sem_acento(t) for t in b.extrair_termos(texto) if len(b.sem_acento(t)) >= 3}
    if not termos_in:
        return None

    rows = con.execute("SELECT id, titulo, afirmacao_original FROM verificacoes").fetchall()
    melhor_id = None
    melhor_score = 0.0
    for r in rows:
        orig_norm = b.sem_acento(r["afirmacao_original"]).strip()
        tit_norm = b.sem_acento(r["titulo"]).strip()
        if txt_norm == orig_norm or txt_norm == tit_norm:
            return obter_verificacao(con, r["id"])
        if len(txt_norm) >= 14 and (txt_norm in orig_norm or orig_norm in txt_norm):
            score = 0.95
        else:
            t_orig = {b.sem_acento(t) for t in b.extrair_termos(r["afirmacao_original"]) if len(b.sem_acento(t)) >= 3}
            t_tit = {b.sem_acento(t) for t in b.extrair_termos(r["titulo"]) if len(b.sem_acento(t)) >= 3}
            alvo = t_orig | t_tit
            inter = termos_in & alvo
            if len(inter) < 2:
                continue
            cobertura_in = len(inter) / max(1, len(termos_in))
            cobertura_orig = len(inter) / max(1, len(t_orig))
            # Evitar falso positivo por palavra genérica isolada
            score = 0.6 * cobertura_in + 0.4 * cobertura_orig
            if cobertura_in < 0.55 and cobertura_orig < 0.55:
                continue
        if score > melhor_score and score >= 0.58:
            melhor_score = score
            melhor_id = r["id"]

    if melhor_id:
        return obter_verificacao(con, melhor_id)
    return None


def _fatiar_afirmacoes(texto: str) -> list[str]:
    partes = [p.strip(" \t\r\n-•*") for p in SENTENCE_SPLIT_RE.split(texto) if p.strip()]
    limpas = [p for p in partes if len(p) >= 6]
    if not limpas:
        return [texto.strip()]
    return limpas[:6]


def passar_pelo_crivo(
    con: sqlite3.Connection,
    texto: str,
    obra: str | None = None,
    modo: str = "auto",
    llm_config_usuario: dict[str, Any] | None = None,
    permitir_url_local: bool = False,
) -> dict[str, Any]:
    entrada = (texto or "").strip()
    if not entrada:
        raise ValueError("Informe uma afirmação, notícia ou trecho para avaliação.")

    modo_norm = (modo or "auto").strip().lower()
    if modo_norm not in ("auto", "local", "llm"):
        modo_norm = "auto"

    # 1. Em modo auto/local, prioriza correspondência forte com caso auditado da Camada 5
    obra_up = obra.upper().strip() if obra and obra.strip() else None
    if modo_norm != "llm":
        caso = _casar_verificacao_existente(con, entrada)
        obra_compativel = (
            not obra_up
            or obra_up == "TODAS"
            or (obra_up == "RE" and any(x.startswith("RE-") for x in (caso["base_consultada"] or [])))
            or obra_up in (caso["base_consultada"] or [])
        ) if caso else False
        if caso and obra_compativel:
            return {
                "modo_analise": "verificacao_auditada",
                "rotulo_modo": "Caso auditado (Camada 5)",
                "nota_transparencia": (
                    f"Corresponde ao caso de verificação auditado {caso['id']} ({caso['arquivo']}). "
                    "Avalia coerência relativamente aos princípios da Doutrina Espírita registrados na base."
                ),
                "verificacao_id": caso["id"],
                "titulo": caso["titulo"],
                "afirmacao_original": entrada,
                "formulacao_caridosa": caso.get("formulacao_caridosa"),
                "veredito_geral": caso["veredito_geral"],
                "confianca": caso["confianca"],
                "cobertura_completa": caso["cobertura_completa"],
                "base_consultada": caso["base_consultada"],
                "afirmacoes_atomicas": caso["afirmacoes_atomicas"],
                "incompativeis_conhecidas": [],
                "fronteira_fontes": caso["fronteira_fontes"],
                "bloco_destaque": caso["bloco_destaque"],
                "blocos_resumo": caso["blocos_resumo"],
                "nos_relacionados": [],
                "alertas_auditoria": [],
                "corpo_md": caso["corpo_md"],
            }

    # 2. Recuperação aterrada (FTS5 + grafo + teses incompatíveis)
    busca_global = buscar_avancada(con, entrada, obra=obra, limite=10)
    obras_disp = _obras_ordenadas(con)
    if obra_up and obra_up != "TODAS":
        if obra_up == "RE":
            base_cons = [c for c in obras_disp if c.startswith("RE-")] or ["RE"]
        else:
            base_cons = [obra_up]
    else:
        base_cons = obras_disp
    alertas_llm: list[str] = []

    # 3. Se LLM estiver configurado (localStorage > .env) e solicitado/auto, roda análise aterrada com trava M-ANTI-ALUCINACAO
    if modo_norm in ("auto", "llm"):
        cfg_llm = llm_mod.resolver_config_llm(
            llm_config_usuario,
            permitir_local=permitir_url_local,
        )
        if cfg_llm:
            try:
                res_llm = llm_mod.analisar_com_llm(con, cfg_llm, entrada, busca_global)
                mapa_obras = _carregar_mapa_obras(con)
                blocos_resumo_llm = []
                for bid in res_llm["blocos_validos"][:10]:
                    br = con.execute(
                        "SELECT id, unidade_id, obra, ordem, tipo, texto FROM blocos WHERE id = ?",
                        (bid,),
                    ).fetchone()
                    if br:
                        blocos_resumo_llm.append(_enriquecer_bloco_resumo(con, mapa_obras, dict(br)))
                fronteira = _fronteira_padrao(base_cons, con=con)
                if res_llm.get("ressalva_geral"):
                    fronteira["nota_caso_md"] = res_llm["ressalva_geral"]
                origem_llm = res_llm.get("origem_llm") or cfg_llm.origem
                sufixo_origem = " · sua chave" if origem_llm == "usuario" else ""
                return {
                    "modo_analise": "llm_aterrado",
                    "origem_llm": origem_llm,
                    "provedor_llm": res_llm.get("provedor_id") or cfg_llm.provedor_id or cfg_llm.provedor,
                    "rotulo_modo": f"LLM aterrado ({res_llm['provedor']} · {res_llm['modelo']}{sufixo_origem})",
                    "nota_transparencia": (
                        "Análise gerada por LLM restrito exclusivamente aos trechos literais recuperados "
                        "(top-N enviado ao prompt a partir da busca FTS5 sobre o universo listado em "
                        "base_consultada). Todos os IDs de bloco e nó foram verificados pela trava "
                        "anti-alucinação (M-ANTI-ALUCINACAO)."
                    ),
                    "verificacao_id": None,
                    "titulo": res_llm["titulo"],
                    "afirmacao_original": entrada,
                    "formulacao_caridosa": res_llm.get("formulacao_caridosa"),
                    "veredito_geral": res_llm["veredito_geral"],
                    "confianca": res_llm["confianca"],
                    "cobertura_completa": res_llm["cobertura_completa"],
                    "base_consultada": base_cons,
                    "afirmacoes_atomicas": res_llm["afirmacoes_atomicas"],
                    "incompativeis_conhecidas": busca_global["incompativeis_conhecidas"],
                    "fronteira_fontes": fronteira,
                    "bloco_destaque": res_llm["blocos_validos"][0] if res_llm["blocos_validos"] else None,
                    "blocos_resumo": blocos_resumo_llm,
                    "nos_relacionados": (busca_global["nos"] + busca_global["nos_expandidos_por_grafo"])[:10],
                    "verificacoes_sugeridas": busca_global["verificacoes"],
                    "alertas_auditoria": res_llm["alertas_auditoria"],
                }
            except Exception as exc:  # noqa: BLE001
                msg_limpa = llm_mod._sanitizar_segredos(str(exc), cfg_llm.api_key)
                alertas_llm.append(f"LLM indisponível ({msg_limpa}); executada triagem local determinística.")
        elif modo_norm == "llm":
            alertas_llm.append(
                "Nenhum LLM configurado (página de Configurações ou .env); executada triagem local determinística."
            )

    # 4. Triagem determinística local (lexical FTS5 + grafo + teses incompatíveis)
    sentencas = _fatiar_afirmacoes(entrada)
    atomicas: list[dict[str, Any]] = []
    blocos_ids_vistos: list[str] = []
    blocos_resumo: list[dict[str, Any]] = []
    nos_vistos: dict[str, dict[str, Any]] = {}

    for idx, sent in enumerate(sentencas, start=1):
        res_s = busca_global if len(sentencas) == 1 else buscar_avancada(con, sent, obra=obra, limite=6)
        ics = res_s["incompativeis_conhecidas"]
        nos_s = res_s["nos"] + res_s["nos_expandidos_por_grafo"]
        blocos_s = res_s["blocos_relacionados_grafo"] + res_s["blocos_busca_direta"]

        # Determinar classificação transparente da triagem (nunca inventa certeza)
        ic_forte = [
            ic for ic in ics
            if (ic["total_termos"] >= 2 and ic["termos_casados"] >= 2)
            or (ic["total_termos"] == 1 and ic["termos_casados"] == 1)
        ]
        if ic_forte:
            ver_a = "INCOMPATIVEL_DIRETO"
            conf_a = "media"
            ic0 = ic_forte[0]
            nota = f" ({ic0['nota']})" if ic0.get("nota") else ""
            explicacao = (
                f"Triagem lexical identificou correspondência com tese incompatível registrada em "
                f"{ic0['principio_id']}: “{ic0['tese']}”{nota}. Confira a citação literal antes de concluir."
            )
        elif nos_s or blocos_s:
            ver_a = "TRIAGEM_LOCAL"
            conf_a = "baixa"
            explicacao = (
                "Foram encontrados princípios, conceitos ou trechos literais relacionados na base. "
                "Esta triagem local não substitui análise lógica completa com LLM/curadoria."
            )
        else:
            ver_a = "NAO_ABORDADO"
            conf_a = "baixa"
            explicacao = (
                "Nenhuma correspondência lexical direta foi encontrada na base compilada atual. "
                "Tente reformular usando termos doutrinários ou consulte a aba Explorar & Buscar."
            )

        bcits_a = []
        # Priorizar bloco de suporte direto da tese incompatível detectada (ex.: LE-q0013-3)
        bl_sup_ic = [ic["bloco_suporte"] for ic in ic_forte if ic.get("bloco_suporte")]
        for bid_ic in bl_sup_ic:
            if bid_ic not in bcits_a:
                bcits_a.append(bid_ic)
            if bid_ic not in blocos_ids_vistos:
                blocos_ids_vistos.insert(0, bid_ic)
        for bl in blocos_s[:5]:
            bid = bl["id"]
            if bid not in bcits_a:
                bcits_a.append(bid)
            if bid not in blocos_ids_vistos:
                blocos_ids_vistos.append(bid)
                blocos_resumo.append(bl)

        ncits_a = []
        nos_rel_a = []
        for n in nos_s[:6]:
            nid = n["id"]
            if nid not in ncits_a:
                ncits_a.append(nid)
                nos_rel_a.append({"id": nid, "tipo": n["tipo"], "titulo": n["titulo"]})
            if nid not in nos_vistos:
                nos_vistos[nid] = n

        atomicas.append({
            "id": f"A{idx}",
            "enunciado": sent,
            "tipo": "triagem_lexical",
            "veredito": ver_a,
            "confianca": conf_a,
            "explicacao": explicacao,
            "blocos_citados": bcits_a,
            "nos_citados": ncits_a,
            "nos_relacionados": nos_rel_a,
            "incompativeis": ic_forte,
        })

    # Síntese geral honesta
    alguma_ic = any(a["veredito"] == "INCOMPATIVEL_DIRETO" for a in atomicas)
    alguma_ev = any(a["veredito"] == "TRIAGEM_LOCAL" for a in atomicas)
    if alguma_ic:
        ver_geral = "INCOMPATIVEL_DIRETO"
        conf_geral = "media"
        ic0 = next(a["incompativeis"][0] for a in atomicas if a.get("incompativeis"))
        titulo = f"Possível contradição direta detectada ({ic0['principio_id']})"
        cobertura = False
    elif alguma_ev:
        ver_geral = "TRIAGEM_LOCAL"
        conf_geral = "media"
        titulo = "Evidências relacionadas encontradas na Codificação"
        cobertura = False
    else:
        ver_geral = "NAO_ABORDADO"
        conf_geral = "baixa"
        titulo = "Sem correspondência lexical direta na base atual"
        cobertura = False

    return {
        "modo_analise": "triagem_local",
        "rotulo_modo": "Triagem local (FTS5 + grafo)",
        "nota_transparencia": (
            "Resultado gerado deterministicamente por busca lexical (BM25), expansão pelo grafo de conceitos "
            "e checagem contra teses em `incompativel_com`. Não é um parecer automático definitivo: "
            "confira sempre as citações literais no painel à direita."
        ),
        "verificacao_id": None,
        "titulo": titulo,
        "afirmacao_original": entrada,
        "formulacao_caridosa": None,
        "veredito_geral": ver_geral,
        "confianca": conf_geral,
        "cobertura_completa": cobertura,
        "base_consultada": base_cons,
        "afirmacoes_atomicas": atomicas,
        "incompativeis_conhecidas": busca_global["incompativeis_conhecidas"],
        "fronteira_fontes": _fronteira_padrao(base_cons, con=con),
        "bloco_destaque": blocos_ids_vistos[0] if blocos_ids_vistos else None,
        "blocos_resumo": blocos_resumo[:10],
        "nos_relacionados": list(nos_vistos.values())[:10],
        "verificacoes_sugeridas": busca_global["verificacoes"],
        "alertas_auditoria": alertas_llm,
    }
