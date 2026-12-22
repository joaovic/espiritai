#!/usr/bin/env python3
"""Consultas ao índice compilado do Crivarium (build/crivarium.db).

IMPORTANTE: esta ferramenta faz busca lexical (FTS5 + BM25) e navegação no
grafo de conhecimento; ela NÃO substitui a análise crítica completa de veredito.
Para evitar interpretações equivocadas (como um "Sim..." de outra questão
parecer resposta à consulta do usuário), todo bloco de resposta exibe a
pergunta original da sua questão e qualquer tese incompatível conhecida é
destacada explicitamente.

Exemplos:
    python3 ferramentas/buscar.py "alienígena"
    python3 ferramentas/buscar.py "Deus deixará de existir"
    python3 ferramentas/buscar.py "panteísmo" --so-nos
    python3 ferramentas/buscar.py --no PR-DEUS-CAUSA-ATRIBUTOS
    python3 ferramentas/buscar.py --impacto P-LE-0001-B
    python3 ferramentas/buscar.py --bloco LE-q0176-2
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DB_PADRAO = RAIZ / "build" / "crivarium.db"

STOPWORDS_PT = {
    "a", "o", "as", "os", "um", "uma", "uns", "umas", "de", "do", "da", "dos", "das",
    "em", "no", "na", "nos", "nas", "por", "pelo", "pela", "para", "com", "sem", "sob",
    "sobre", "entre", "ate", "e", "ou", "mas", "nem", "se", "que", "qual", "quais",
    "quem", "onde", "como", "quando", "porque", "eu", "tu", "ele", "ela", "nos", "vos",
    "eles", "elas", "me", "te", "lhe", "meu", "minha", "seu", "sua", "esse", "essa",
    "este", "esta", "isso", "isto", "ser", "estar", "ter", "haver", "ir", "vir",
    "pode", "podem", "posso", "eh", "sao", "foi", "era", "ha", "ao", "aos", "mais",
    "muito", "muita", "todo", "toda", "todos", "todas", "ja", "so", "nao", "sim",
}

TOKEN_RE = re.compile(r"[0-9A-Za-zÀ-ÿ]+")


def sem_acento(texto: str) -> str:
    s = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def abrir_db(db_path: Path = DB_PADRAO) -> sqlite3.Connection:
    if not db_path.exists():
        raise FileNotFoundError(
            f"Banco compilado não encontrado em {db_path}. "
            "Rode primeiro: python3 ferramentas/compilar.py"
        )
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def extrair_termos(consulta: str) -> list[str]:
    brutos = TOKEN_RE.findall(consulta)
    filtrados = [t for t in brutos if sem_acento(t) not in STOPWORDS_PT and len(t) >= 2]
    return filtrados or brutos


def montar_fts(termos: list[str], operador: str = "AND", prefixo: bool = True) -> str:
    pecas = []
    for t in termos:
        seguro = t.replace('"', "")
        if prefixo and len(seguro) >= 4:
            pecas.append(f'"{seguro}"*')
        else:
            pecas.append(f'"{seguro}"')
    return f" {operador} ".join(pecas)


def contar_termos_presentes(texto: str, termos: list[str]) -> int:
    alvo = sem_acento(texto)
    hits = 0
    for t in termos:
        nt = sem_acento(t)
        if nt in alvo:
            hits += 1
    return hits


def consultar_fts(
    con: sqlite3.Connection,
    sql_template: str,
    consulta: str,
    params_extra: tuple,
    limite: int,
    permitir_or: bool = True,
) -> tuple[list[sqlite3.Row], str]:
    """Executa busca FTS5; tenta AND primeiro e só usa OR se permitido. Retorna (linhas, modo)."""
    termos = extrair_termos(consulta)
    if not termos:
        return [], "vazio"
    expr_and = montar_fts(termos, operador="AND", prefixo=True)
    try:
        rows = con.execute(sql_template, (expr_and, *params_extra, limite)).fetchall()
    except sqlite3.OperationalError:
        rows = []
    if rows or len(termos) == 1 or not permitir_or:
        return rows, "AND"
    expr_or = montar_fts(termos, operador="OR", prefixo=True)
    try:
        rows = con.execute(sql_template, (expr_or, *params_extra, limite)).fetchall()
    except sqlite3.OperationalError:
        rows = []
    return rows, "OR"


def pergunta_do_bloco(con: sqlite3.Connection, unidade_id: str, ordem: int) -> str | None:
    """Retorna a pergunta ou subpergunta imediatamente anterior ao bloco na mesma questão."""
    row = con.execute(
        """
        SELECT texto FROM blocos
        WHERE unidade_id = ? AND tipo IN ('pergunta', 'subpergunta') AND ordem < ?
        ORDER BY ordem DESC LIMIT 1
        """,
        (unidade_id, ordem),
    ).fetchone()
    if row:
        return row["texto"]
    row = con.execute(
        "SELECT texto FROM blocos WHERE unidade_id = ? AND tipo = 'pergunta' ORDER BY ordem LIMIT 1",
        (unidade_id,),
    ).fetchone()
    return row["texto"] if row else None


def buscar_texto(
    con: sqlite3.Connection,
    consulta: str,
    limite_nos: int = 8,
    limite_blocos: int = 8,
    obra: str | None = None,
    voz: str | None = None,
    incluir_revogados: bool = False,
) -> dict:
    termos = extrair_termos(consulta)

    # 1. Busca em teses incompatíveis conhecidas (match direto de contradição!)
    incomp_rows = con.execute(
        """
        SELECT pi.principio_id, n.titulo AS principio_titulo, n.enunciado AS principio_enunciado,
               pi.tese, pi.tipo_incompatibilidade, pi.nota
        FROM principios_incompativeis pi
        JOIN nos n ON n.id = pi.principio_id
        WHERE n.status = 'aceito'
        """
    ).fetchall()
    incompativeis_match: list[dict] = []
    min_termos_ic = 2 if len(termos) >= 2 else 1
    for r in incomp_rows:
        qtd = contar_termos_presentes(r["tese"], termos)
        if qtd >= min_termos_ic:
            item = dict(r)
            item["termos_casados"] = qtd
            item["total_termos"] = len(termos)
            incompativeis_match.append(item)
    incompativeis_match.sort(key=lambda x: (-x["termos_casados"], x["principio_id"]))

    # 2. Busca em nós (Camadas 1–4)
    filtro_status = "" if incluir_revogados else "AND n.status != 'revogado'"
    sql_nos = f"""
        SELECT n.id, n.tipo, n.status, n.nivel_autoridade, n.titulo, n.enunciado, n.citacao,
               bm25(fts_nos, 0, 0, 0, 4.0, 3.0, 2.0, 5.0, 4.0, 1.0) AS score
        FROM fts_nos
        JOIN nos n ON n.id = fts_nos.no_id
        WHERE fts_nos MATCH ? {filtro_status}
        ORDER BY score
        LIMIT ?
    """
    nos_rows, modo_nos = consultar_fts(con, sql_nos, consulta, (), limite_nos, permitir_or=True)
    nos = [dict(r) for r in nos_rows]
    # Se caiu em OR com >= 3 termos, filtra nós fracos que não casem ao menos 2 termos em nenhum campo indexado
    if modo_nos == "OR" and len(termos) >= 3:
        filtrados = []
        for n in nos:
            bloco_txt = f"{n['titulo']} {n['enunciado'] or ''} {n['citacao'] or ''}"
            if contar_termos_presentes(bloco_txt, termos) >= 2:
                filtrados.append(n)
        if filtrados:
            nos = filtrados
    ids_encontrados = {n["id"] for n in nos}

    # 3. Expansão pelo grafo:
    #    (a) a partir de Conceitos encontrados -> Princípios, Proposições e blocos
    #    (b) a partir de teses incompatíveis / Princípios encontrados -> Proposições de suporte e blocos
    expandidos_nos: list[dict] = []
    blocos_relacionados_ids: list[str] = []

    conceitos_hit = [n["id"] for n in nos if n["tipo"] == "Conceito"]
    if conceitos_hit:
        ph = ",".join("?" * len(conceitos_hit))
        rel_rows = con.execute(
            f"""
            SELECT DISTINCT n.id, n.tipo, n.status, n.nivel_autoridade, n.titulo, n.enunciado,
                   a.destino AS via_no
            FROM arestas a
            JOIN nos n ON n.id = a.origem
            WHERE a.tipo = 'usa_conceito' AND a.destino IN ({ph})
              AND n.status != 'revogado'
            ORDER BY CASE n.tipo WHEN 'Principio' THEN 1 WHEN 'Proposicao' THEN 2 ELSE 3 END, n.id
            """,
            conceitos_hit,
        ).fetchall()
        for r in rel_rows:
            if r["id"] not in ids_encontrados:
                expandidos_nos.append(dict(r))
                ids_encontrados.add(r["id"])
        for r in con.execute(
            f"SELECT DISTINCT destino FROM arestas WHERE tipo = 'cita_bloco' AND origem IN ({ph})",
            conceitos_hit,
        ).fetchall():
            if r["destino"] not in blocos_relacionados_ids:
                blocos_relacionados_ids.append(r["destino"])

    # Expansão de Princípios (em especial os que tiveram match em incompativel_com!) -> Proposições de suporte relevantes
    princ_ids = list(dict.fromkeys(
        [ic["principio_id"] for ic in incompativeis_match]
        + [n["id"] for n in nos if n["tipo"] == "Principio"]
    ))
    if princ_ids:
        ph = ",".join("?" * len(princ_ids))
        # Primeiro, proposições citadas explicitamente na nota da tese incompatível (ex.: "Contradiz P-LE-0013-A")
        notas_refs: list[str] = []
        for ic in incompativeis_match:
            notas_refs.extend(re.findall(r"\bP-[A-Z0-9-]+\b", ic.get("nota") or ""))
        if notas_refs:
            ph_nr = ",".join("?" * len(notas_refs))
            for r in con.execute(
                f"""
                SELECT id, tipo, status, nivel_autoridade, titulo, enunciado, citacao
                FROM nos WHERE id IN ({ph_nr}) AND status != 'revogado'
                """,
                notas_refs,
            ).fetchall():
                if r["id"] not in ids_encontrados:
                    d = dict(r)
                    d["via_no"] = "tese_incompativel"
                    expandidos_nos.insert(0, d)
                    ids_encontrados.add(r["id"])
            for r in con.execute(
                f"SELECT DISTINCT destino FROM arestas WHERE tipo = 'cita_bloco' AND origem IN ({ph_nr})",
                notas_refs,
            ).fetchall():
                if r["destino"] not in blocos_relacionados_ids:
                    blocos_relacionados_ids.insert(0, r["destino"])

    # 4. Busca em verificações (Camada 5) — só mantém se casar AND, ou se em OR casar >= 2 termos no título/afirmação!
    sql_verif = """
        SELECT v.id, v.titulo, v.afirmacao_original, v.veredito_geral, v.confianca, v.cobertura_completa,
               bm25(fts_verificacoes, 0, 0, 4.0, 4.0, 1.0) AS score
        FROM fts_verificacoes
        JOIN verificacoes v ON v.id = fts_verificacoes.verificacao_id
        WHERE fts_verificacoes MATCH ?
        ORDER BY score
        LIMIT ?
    """
    verif_rows, modo_verif = consultar_fts(con, sql_verif, consulta, (), 5, permitir_or=(len(termos) <= 2))
    verifs = []
    for r in verif_rows:
        d = dict(r)
        if modo_verif == "OR" and len(termos) >= 2:
            if contar_termos_presentes(f"{d['titulo']} {d['afirmacao_original']}", termos) < 2:
                continue
        d["modo_busca"] = modo_verif
        verifs.append(d)

    # 5. Busca em blocos literais (Camada 0) — sempre acompanhados da pergunta original da questão!
    filtros_b = []
    extra_b: list = []
    if obra:
        filtros_b.append("b.obra = ?")
        extra_b.append(obra)
    if voz:
        filtros_b.append("b.tipo = ?")
        extra_b.append(voz)
    where_extra = ("AND " + " AND ".join(filtros_b)) if filtros_b else ""
    sql_blocos = f"""
        SELECT b.id, b.unidade_id, b.obra, b.ordem, b.tipo, u.questao, u.parte, u.capitulo, u.secao,
               snippet(fts_blocos, 5, '«', '»', '…', 24) AS trecho,
               b.texto,
               bm25(fts_blocos, 0, 0, 0, 0, 2.0, 1.0) AS score
        FROM fts_blocos
        JOIN blocos b ON b.id = fts_blocos.bloco_id
        JOIN unidades u ON u.id = b.unidade_id
        WHERE fts_blocos MATCH ? {where_extra}
        ORDER BY score
        LIMIT ?
    """
    blocos_raw, modo_blocos = consultar_fts(con, sql_blocos, consulta, tuple(extra_b), limite_blocos, permitir_or=False)
    blocos_rows = []
    for r in blocos_raw:
        d = dict(r)
        d["pergunta_questao"] = pergunta_do_bloco(con, d["unidade_id"], d["ordem"])
        d["modo_busca"] = modo_blocos
        blocos_rows.append(d)

    # Blocos expandidos via grafo (Conceitos e Proposições de suporte às teses incompatíveis)
    blocos_expandidos: list[dict] = []
    ids_b = {b["id"] for b in blocos_rows}
    if blocos_relacionados_ids:
        alvos_ex = [bid for bid in blocos_relacionados_ids if bid not in ids_b][:limite_blocos]
        if alvos_ex:
            ph = ",".join("?" * len(alvos_ex))
            rows_ex = con.execute(
                f"""
                SELECT b.id, b.unidade_id, b.obra, b.ordem, b.tipo, u.questao, u.parte, u.capitulo, u.secao,
                       b.texto
                FROM blocos b
                JOIN unidades u ON u.id = b.unidade_id
                WHERE b.id IN ({ph})
                ORDER BY b.id
                """,
                alvos_ex,
            ).fetchall()
            for r in rows_ex:
                d = dict(r)
                d["pergunta_questao"] = pergunta_do_bloco(con, d["unidade_id"], d["ordem"])
                blocos_expandidos.append(d)

    return {
        "aviso_ferramenta": "Busca lexical e por grafo (não substitui análise crítica completa de veredito).",
        "consulta": consulta,
        "termos": termos,
        "incompativeis_conhecidas": incompativeis_match,
        "nos": nos,
        "nos_expandidos_por_grafo": expandidos_nos,
        "verificacoes": verifs,
        "blocos_relacionados_grafo": blocos_expandidos,
        "blocos_busca_direta": blocos_rows,
        # Aliases de compatibilidade
        "nos_expandidos_por_conceito": expandidos_nos,
        "blocos": blocos_rows,
        "blocos_expandidos_por_conceito": blocos_expandidos,
    }


def inspecionar_no(con: sqlite3.Connection, no_id: str) -> dict | None:
    row = con.execute("SELECT * FROM nos WHERE id = ?", (no_id,)).fetchone()
    if not row:
        return None
    d = dict(row)
    d["dados"] = json.loads(d.pop("dados_json"))
    d["saidas"] = [
        dict(r) for r in con.execute(
            "SELECT tipo, destino, destino_camada, nota FROM arestas WHERE origem = ? ORDER BY tipo, destino",
            (no_id,),
        ).fetchall()
    ]
    d["entradas"] = [
        dict(r) for r in con.execute(
            "SELECT tipo, origem, nota FROM arestas WHERE destino = ? AND destino_camada = 'no' ORDER BY tipo, origem",
            (no_id,),
        ).fetchall()
    ]
    d["incompativel_com"] = [
        dict(r) for r in con.execute(
            "SELECT tese, tipo_incompatibilidade, nota FROM principios_incompativeis WHERE principio_id = ?",
            (no_id,),
        ).fetchall()
    ]
    d["blocos_literais"] = [
        dict(r) for r in con.execute(
            """
            SELECT b.id, b.unidade_id, b.tipo, u.questao, u.secao, b.texto
            FROM arestas a
            JOIN blocos b ON b.id = a.destino
            JOIN unidades u ON u.id = b.unidade_id
            WHERE a.origem = ? AND a.tipo = 'cita_bloco'
            ORDER BY b.id
            """,
            (no_id,),
        ).fetchall()
    ]
    return d


def analisar_impacto(con: sqlite3.Connection, no_id: str) -> dict | None:
    raiz = con.execute("SELECT id, tipo, status, titulo FROM nos WHERE id = ?", (no_id,)).fetchone()
    if not raiz:
        return None
    rows = con.execute(
        """
        WITH RECURSIVE imp(id, via_tipo, de_no, profundidade) AS (
            SELECT a.origem, a.tipo, a.destino, 1
            FROM arestas a
            WHERE a.destino = ? AND a.destino_camada = 'no'
              AND a.tipo IN ('depends_on', 'suporte')
            UNION ALL
            SELECT a.origem, a.tipo, a.destino, imp.profundidade + 1
            FROM arestas a
            JOIN imp ON a.destino = imp.id
            WHERE a.destino_camada = 'no'
              AND a.tipo IN ('depends_on', 'suporte')
              AND imp.profundidade < 12
        )
        SELECT n.id, n.tipo, n.status, n.titulo,
               MIN(imp.profundidade) AS profundidade,
               GROUP_CONCAT(DISTINCT imp.via_tipo || ':' || imp.de_no) AS caminhos
        FROM imp
        JOIN nos n ON n.id = imp.id
        GROUP BY n.id
        ORDER BY profundidade, n.tipo, n.id
        """,
        (no_id,),
    ).fetchall()
    return {
        "origem": dict(raiz),
        "impactados": [dict(r) for r in rows],
    }


def inspecionar_bloco(con: sqlite3.Connection, bloco_id: str) -> dict | None:
    b = con.execute("SELECT * FROM blocos WHERE id = ?", (bloco_id,)).fetchone()
    if not b:
        return None
    u = con.execute("SELECT * FROM unidades WHERE id = ?", (b["unidade_id"],)).fetchone()
    contexto = [
        dict(r) for r in con.execute(
            "SELECT id, ordem, tipo, sub, texto FROM blocos WHERE unidade_id = ? ORDER BY ordem",
            (b["unidade_id"],),
        ).fetchall()
    ]
    nos_citam = [
        dict(r) for r in con.execute(
            """
            SELECT n.id, n.tipo, n.status, n.titulo
            FROM arestas a JOIN nos n ON n.id = a.origem
            WHERE a.destino = ? AND a.tipo = 'cita_bloco'
            ORDER BY n.tipo, n.id
            """,
            (bloco_id,),
        ).fetchall()
    ]
    verifs_citam = [
        dict(r) for r in con.execute(
            """
            SELECT DISTINCT v.id, v.titulo, v.veredito_geral
            FROM verificacao_blocos vb JOIN verificacoes v ON v.id = vb.verificacao_id
            WHERE vb.bloco_id = ?
            ORDER BY v.id
            """,
            (bloco_id,),
        ).fetchall()
    ]
    return {
        "bloco": dict(b),
        "unidade": dict(u),
        "contexto": contexto,
        "nos_que_citam": nos_citam,
        "verificacoes_que_citam": verifs_citam,
    }


# ---------------------------------------------------------------------------
# Impressão segura para terminal (sem trechos fora de contexto!)
# ---------------------------------------------------------------------------

def imprimir_bloco_com_contexto(b: dict, texto_campo: str = "trecho"):
    loc = f"q.{b['questao']}" if b.get("questao") else b["unidade_id"]
    secao = f" — {b['secao']}" if b.get("secao") else ""
    print(f"  {b['id']} ({b['obra']} {loc}, {b['tipo']}{secao})")
    if b.get("pergunta_questao") and b["tipo"] != "pergunta":
        print(f"    Pergunta original ({loc}): {b['pergunta_questao']}")
    txt = b.get(texto_campo) or b["texto"]
    if len(txt) > 220 and texto_campo == "texto":
        txt = txt[:220] + "…"
    print(f"    Trecho: {txt}")


def imprimir_busca(res: dict, so_nos: bool = False, so_blocos: bool = False):
    print(f"Consulta: {res['consulta']!r}  (termos: {res['termos']})")
    print(f"Nota: {res['aviso_ferramenta']}")

    if not so_blocos:
        if res["incompativeis_conhecidas"]:
            print(f"\n=== ⚠ Teses incompatíveis conhecidas ({len(res['incompativeis_conhecidas'])}) ===")
            for ic in res["incompativeis_conhecidas"]:
                nota = f" ({ic['nota']})" if ic.get("nota") else ""
                print(
                    f"  [{ic['tipo_incompatibilidade']}] {ic['principio_id']}: "
                    f"“{ic['tese']}”{nota}"
                )

        print(f"\n=== Nós de conhecimento ({len(res['nos'])}) ===")
        for n in res["nos"]:
            nv = f" N{n['nivel_autoridade']}" if n.get("nivel_autoridade") else ""
            print(f"  [{n['tipo']}{nv}] {n['id']} ({n['status']}) — {n['enunciado'] or n['titulo']}")

        if res["nos_expandidos_por_grafo"]:
            print(f"\n=== Expandidos pelo grafo ({len(res['nos_expandidos_por_grafo'])}) ===")
            for n in res["nos_expandidos_por_grafo"]:
                print(f"  [{n['tipo']}] {n['id']} (via {n['via_no']}) — {n['enunciado'] or n['titulo']}")

        if res["verificacoes"]:
            print(f"\n=== Casos de verificação ({len(res['verificacoes'])}) ===")
            for v in res["verificacoes"]:
                cob = "completa" if v["cobertura_completa"] else "parcial"
                print(f"  [{v['veredito_geral']}] {v['id']} ({cob}) — {v['titulo']}")

    if not so_nos:
        if res["blocos_relacionados_grafo"]:
            print(f"\n=== Blocos literais ligados aos princípios/conceitos ({len(res['blocos_relacionados_grafo'])}) ===")
            for b in res["blocos_relacionados_grafo"]:
                imprimir_bloco_com_contexto(b, texto_campo="texto")

        print(f"\n=== Ocorrências textuais nos livros — busca por palavras ({len(res['blocos_busca_direta'])}) ===")
        for b in res["blocos_busca_direta"]:
            imprimir_bloco_com_contexto(b, texto_campo="trecho")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("consulta", nargs="?", help="texto livre para buscar")
    ap.add_argument("--db", type=Path, default=DB_PADRAO, help="caminho do crivarium.db")
    ap.add_argument("--no", dest="no_id", help="inspecionar um nó completo pelo ID")
    ap.add_argument("--impacto", dest="impacto_id", help="analisar descendentes impactados por um nó (CTE recursiva)")
    ap.add_argument("--bloco", dest="bloco_id", help="inspecionar um bloco literal e seu contexto")
    ap.add_argument("--so-nos", action="store_true", help="exibir apenas nós e verificações")
    ap.add_argument("--so-blocos", action="store_true", help="exibir apenas blocos literais da Camada 0")
    ap.add_argument("--obra", help="filtrar blocos por código da obra (ex.: LE)")
    ap.add_argument("--voz", help="filtrar blocos por tipo/voz (ex.: resposta, comentario, exposicao)")
    ap.add_argument("--incluir-revogados", action="store_true", help="incluir nós revogados na busca")
    ap.add_argument("--limite", type=int, default=8, help="limite de resultados por seção")
    ap.add_argument("--json", action="store_true", help="imprimir resposta em JSON")
    args = ap.parse_args()

    try:
        con = abrir_db(args.db)
    except FileNotFoundError as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1

    try:
        if args.no_id:
            res = inspecionar_no(con, args.no_id)
            if not res:
                print(f"Nó não encontrado: {args.no_id}", file=sys.stderr)
                return 1
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            else:
                print(f"[{res['tipo']}] {res['id']} ({res['status']}, scope={res['scope']})")
                print(f"Título:    {res['titulo']}")
                if res["enunciado"]:
                    print(f"Enunciado: {res['enunciado']}")
                if res["citacao"]:
                    print(f"Citação:   “{res['citacao']}”")
                if res["incompativel_com"]:
                    print("Incompatível com:")
                    for ic in res["incompativel_com"]:
                        print(f"  - [{ic['tipo_incompatibilidade']}] {ic['tese']}")
                if res["saidas"]:
                    print("Arestas de saída:")
                    for a in res["saidas"]:
                        print(f"  --{a['tipo']}--> {a['destino']}")
                if res["entradas"]:
                    print("Referenciado por:")
                    for a in res["entradas"]:
                        print(f"  <--{a['tipo']}-- {a['origem']}")
                if res["blocos_literais"]:
                    print("Blocos literais (Camada 0):")
                    for b in res["blocos_literais"]:
                        print(f"  {b['id']} ({b['tipo']}): {b['texto']}")
            return 0

        if args.impacto_id:
            res = analisar_impacto(con, args.impacto_id)
            if not res:
                print(f"Nó não encontrado: {args.impacto_id}", file=sys.stderr)
                return 1
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            else:
                o = res["origem"]
                print(f"Análise de impacto a partir de {o['id']} ([{o['tipo']}] {o['status']} — {o['titulo']}):")
                if not res["impactados"]:
                    print("  Nenhum nó dependente.")
                for imp in res["impactados"]:
                    print(
                        f"  nível {imp['profundidade']}: [{imp['tipo']}] {imp['id']} ({imp['status']}) "
                        f"via {imp['caminhos']} — {imp['titulo']}"
                    )
            return 0

        if args.bloco_id:
            res = inspecionar_bloco(con, args.bloco_id)
            if not res:
                print(f"Bloco não encontrado: {args.bloco_id}", file=sys.stderr)
                return 1
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            else:
                u = res["unidade"]
                print(f"{res['bloco']['id']} — {u['obra']} | {u['id']} | {u['secao'] or u['titulo'] or ''}")
                print("\nContexto completo:")
                for b in res["contexto"]:
                    marca = ">>> " if b["id"] == args.bloco_id else "    "
                    print(f"{marca}{b['id']} [{b['tipo']}]: {b['texto']}")
                if res["nos_que_citam"]:
                    print("\nCitado pelos nós:")
                    for n in res["nos_que_citam"]:
                        print(f"  [{n['tipo']}] {n['id']} ({n['status']}) — {n['titulo']}")
                if res["verificacoes_que_citam"]:
                    print("\nCitado pelas verificações:")
                    for v in res["verificacoes_que_citam"]:
                        print(f"  [{v['veredito_geral']}] {v['id']} — {v['titulo']}")
            return 0

        if not args.consulta:
            ap.print_help()
            return 1

        res = buscar_texto(
            con,
            args.consulta,
            limite_nos=args.limite,
            limite_blocos=args.limite,
            obra=args.obra,
            voz=args.voz,
            incluir_revogados=args.incluir_revogados,
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            imprimir_busca(res, so_nos=args.so_nos, so_blocos=args.so_blocos)
        return 0
    finally:
        con.close()


if __name__ == "__main__":
    sys.exit(main())
