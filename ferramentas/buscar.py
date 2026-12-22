#!/usr/bin/env python3
"""Consultas ao índice compilado do Crivarium (build/crivarium.db).

Oferece busca lexical (FTS5 + BM25) com expansão automática pelo grafo de
conceitos, inspeção de nós/blocos e análise de impacto via CTE recursiva SQL.

Exemplos:
    python3 ferramentas/buscar.py "alienígena"
    python3 ferramentas/buscar.py "panteísmo" --so-nos
    python3 ferramentas/buscar.py "reencarnar em animal" --so-blocos --voz resposta
    python3 ferramentas/buscar.py --no PR-DEUS-CAUSA-ATRIBUTOS
    python3 ferramentas/buscar.py --impacto P-LE-0001-B
    python3 ferramentas/buscar.py --bloco LE-q0176-2
    python3 ferramentas/buscar.py "inferno eterno" --json
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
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
    filtrados = [t for t in brutos if t.lower() not in STOPWORDS_PT and len(t) >= 2]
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


def consultar_fts(con: sqlite3.Connection, sql_template: str, consulta: str, params_extra: tuple, limite: int):
    termos = extrair_termos(consulta)
    if not termos:
        return []
    for op in ("AND", "OR"):
        expr = montar_fts(termos, operador=op, prefixo=True)
        try:
            rows = con.execute(sql_template, (expr, *params_extra, limite)).fetchall()
        except sqlite3.OperationalError:
            rows = []
        if rows or len(termos) == 1:
            return rows
    return []


def buscar_texto(
    con: sqlite3.Connection,
    consulta: str,
    limite_nos: int = 8,
    limite_blocos: int = 8,
    obra: str | None = None,
    voz: str | None = None,
    incluir_revogados: bool = False,
) -> dict:
    # 1. Busca em nós (Camadas 1–4)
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
    nos_rows = consultar_fts(con, sql_nos, consulta, (), limite_nos)
    nos = [dict(r) for r in nos_rows]
    ids_encontrados = {n["id"] for n in nos}

    # 2. Expansão pelo grafo a partir de Conceitos encontrados (sinônimos -> Princípios/Proposições/Blocos)
    expandidos_nos: list[dict] = []
    blocos_por_conceito: list[str] = []
    conceitos_hit = [n["id"] for n in nos if n["tipo"] == "Conceito"]
    if conceitos_hit:
        placeholders = ",".join("?" * len(conceitos_hit))
        rel_rows = con.execute(
            f"""
            SELECT DISTINCT n.id, n.tipo, n.status, n.nivel_autoridade, n.titulo, n.enunciado,
                   a.destino AS via_conceito
            FROM arestas a
            JOIN nos n ON n.id = a.origem
            WHERE a.tipo = 'usa_conceito' AND a.destino IN ({placeholders})
              AND n.status != 'revogado'
            ORDER BY CASE n.tipo WHEN 'Principio' THEN 1 WHEN 'Proposicao' THEN 2 ELSE 3 END, n.id
            """,
            conceitos_hit,
        ).fetchall()
        for r in rel_rows:
            if r["id"] not in ids_encontrados:
                expandidos_nos.append(dict(r))
                ids_encontrados.add(r["id"])

        bref_rows = con.execute(
            f"""
            SELECT DISTINCT destino FROM arestas
            WHERE tipo = 'cita_bloco' AND origem IN ({placeholders})
            """,
            conceitos_hit,
        ).fetchall()
        blocos_por_conceito = [r["destino"] for r in bref_rows]

    # 3. Busca em verificações (Camada 5)
    sql_verif = """
        SELECT v.id, v.titulo, v.veredito_geral, v.confianca, v.cobertura_completa,
               bm25(fts_verificacoes) AS score
        FROM fts_verificacoes
        JOIN verificacoes v ON v.id = fts_verificacoes.verificacao_id
        WHERE fts_verificacoes MATCH ?
        ORDER BY score
        LIMIT ?
    """
    verifs = [dict(r) for r in consultar_fts(con, sql_verif, consulta, (), 5)]

    # 4. Busca em blocos literais (Camada 0)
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
        SELECT b.id, b.unidade_id, b.obra, b.tipo, u.questao, u.parte, u.capitulo, u.secao,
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
    blocos_rows = [dict(r) for r in consultar_fts(con, sql_blocos, consulta, tuple(extra_b), limite_blocos)]

    # Se não houve match lexical direto nos blocos (ex.: termo popular como "alienígena"),
    # traz os blocos referenciados pelos Conceitos encontrados.
    blocos_expandidos: list[dict] = []
    ids_b = {b["id"] for b in blocos_rows}
    if blocos_por_conceito and len(blocos_rows) < limite_blocos:
        faltam = [bid for bid in blocos_por_conceito if bid not in ids_b][: limite_blocos - len(blocos_rows)]
        if faltam:
            ph = ",".join("?" * len(faltam))
            rows_ex = con.execute(
                f"""
                SELECT b.id, b.unidade_id, b.obra, b.tipo, u.questao, u.parte, u.capitulo, u.secao,
                       b.texto
                FROM blocos b
                JOIN unidades u ON u.id = b.unidade_id
                WHERE b.id IN ({ph})
                ORDER BY b.id
                """,
                faltam,
            ).fetchall()
            blocos_expandidos = [dict(r) for r in rows_ex]

    return {
        "consulta": consulta,
        "termos": extrair_termos(consulta),
        "nos": nos,
        "nos_expandidos_por_conceito": expandidos_nos,
        "verificacoes": verifs,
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
    # CTE recursiva: quem depende de `no_id` (via depends_on ou suporte), em qualquer profundidade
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
# Impressão legível para terminal
# ---------------------------------------------------------------------------

def imprimir_busca(res: dict, so_nos: bool = False, so_blocos: bool = False):
    print(f"Consulta: {res['consulta']!r}  (termos: {res['termos']})")
    if not so_blocos:
        print(f"\n=== Nós de conhecimento ({len(res['nos'])}) ===")
        for n in res["nos"]:
            nv = f" N{n['nivel_autoridade']}" if n.get("nivel_autoridade") else ""
            print(f"  [{n['tipo']}{nv}] {n['id']} ({n['status']}) — {n['enunciado'] or n['titulo']}")
        if res["nos_expandidos_por_conceito"]:
            print(f"\n=== Expandidos via grafo de Conceitos ({len(res['nos_expandidos_por_conceito'])}) ===")
            for n in res["nos_expandidos_por_conceito"]:
                print(f"  [{n['tipo']}] {n['id']} (via {n['via_conceito']}) — {n['enunciado'] or n['titulo']}")
        if res["verificacoes"]:
            print(f"\n=== Casos de verificação ({len(res['verificacoes'])}) ===")
            for v in res["verificacoes"]:
                cob = "completa" if v["cobertura_completa"] else "parcial"
                print(f"  [{v['veredito_geral']}] {v['id']} ({cob}) — {v['titulo']}")
    if not so_nos:
        print(f"\n=== Blocos literais — busca direta ({len(res['blocos'])}) ===")
        for b in res["blocos"]:
            loc = f"q.{b['questao']}" if b["questao"] else b["unidade_id"]
            print(f"  {b['id']} ({b['obra']} {loc}, {b['tipo']}): {b['trecho']}")
        if res["blocos_expandidos_por_conceito"]:
            print(f"\n=== Blocos literais — via Conceitos ({len(res['blocos_expandidos_por_conceito'])}) ===")
            for b in res["blocos_expandidos_por_conceito"]:
                loc = f"q.{b['questao']}" if b["questao"] else b["unidade_id"]
                trecho = b["texto"][:180] + ("…" if len(b["texto"]) > 180 else "")
                print(f"  {b['id']} ({b['obra']} {loc}, {b['tipo']}): {trecho}")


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
