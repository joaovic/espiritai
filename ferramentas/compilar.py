#!/usr/bin/env python3
"""Compilador do EspiritAI: Git (Markdown/YAML/JSONL) -> SQLite FTS5 + grafo JSON.

Roda a validação estrita (`verificar.py`) antes de compilar, garantindo que apenas
conhecimento íntegro e rastreável entre no artefato de consulta.

Saídas padrão em ``build/`` (geradas deterministicamente; pasta ignorada pelo git):
  * ``build/espiritai.db``  – banco relacional SQLite + colunas JSON + índices FTS5;
  * ``build/grafo.json``    – grafo de conhecimento pronto para visualização web/mobile.

Uso:
    python3 ferramentas/compilar.py [--saida DIR] [--sem-estrito]
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verificar as v  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
SAIDA_PADRAO = RAIZ / "build"
VERSAO_ESQUEMA = "2.0"

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = DELETE;

CREATE TABLE meta_build (
    chave TEXT PRIMARY KEY,
    valor TEXT NOT NULL
);

CREATE TABLE obras (
    codigo TEXT PRIMARY KEY,
    titulo TEXT NOT NULL,
    autor TEXT,
    traducao TEXT,
    editora TEXT,
    nivel INTEGER NOT NULL DEFAULT 1,
    pdf_sha256 TEXT,
    dados_json TEXT NOT NULL
);

CREATE TABLE unidades (
    id TEXT PRIMARY KEY,
    obra TEXT NOT NULL REFERENCES obras(codigo),
    grupo TEXT NOT NULL,
    questao INTEGER,
    tipo_item TEXT NOT NULL,
    parte INTEGER,
    parte_titulo TEXT,
    capitulo INTEGER,
    capitulo_titulo TEXT,
    secao TEXT,
    titulo TEXT,
    paginas_json TEXT NOT NULL
);

CREATE TABLE blocos (
    id TEXT PRIMARY KEY,
    unidade_id TEXT NOT NULL REFERENCES unidades(id),
    obra TEXT NOT NULL REFERENCES obras(codigo),
    ordem INTEGER NOT NULL,
    tipo TEXT NOT NULL,
    sub TEXT,
    texto TEXT NOT NULL,
    paginas_json TEXT NOT NULL
);

CREATE TABLE nos (
    id TEXT PRIMARY KEY,
    tipo TEXT NOT NULL,
    status TEXT NOT NULL,
    scope TEXT,
    nivel_autoridade INTEGER,
    titulo TEXT NOT NULL,
    enunciado TEXT,
    voz TEXT,
    modalidade TEXT,
    polaridade TEXT,
    citacao TEXT,
    arquivo TEXT NOT NULL,
    corpo_md TEXT NOT NULL,
    dados_json TEXT NOT NULL
);

CREATE TABLE arestas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    origem TEXT NOT NULL REFERENCES nos(id),
    destino TEXT NOT NULL,
    tipo TEXT NOT NULL,
    destino_camada TEXT NOT NULL CHECK (destino_camada IN ('no', 'bloco')),
    nota TEXT
);

CREATE TABLE conceitos_termos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conceito_id TEXT NOT NULL REFERENCES nos(id),
    termo TEXT NOT NULL,
    origem_termo TEXT NOT NULL
);

CREATE TABLE principios_incompativeis (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    principio_id TEXT NOT NULL REFERENCES nos(id),
    tese TEXT NOT NULL,
    tipo_incompatibilidade TEXT NOT NULL,
    nota TEXT
);

CREATE TABLE verificacoes (
    id TEXT PRIMARY KEY,
    titulo TEXT NOT NULL,
    data TEXT NOT NULL,
    veredito_geral TEXT NOT NULL,
    confianca TEXT NOT NULL,
    cobertura_completa INTEGER NOT NULL,
    afirmacao_original TEXT NOT NULL,
    formulacao_caridosa TEXT,
    base_consultada_json TEXT NOT NULL,
    obras_faltantes_json TEXT NOT NULL,
    arquivo TEXT NOT NULL,
    corpo_md TEXT NOT NULL,
    dados_json TEXT NOT NULL
);

CREATE TABLE afirmacoes_atomicas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    verificacao_id TEXT NOT NULL REFERENCES verificacoes(id),
    atom_id TEXT NOT NULL,
    enunciado TEXT NOT NULL,
    tipo TEXT NOT NULL,
    veredito TEXT NOT NULL,
    confianca TEXT NOT NULL,
    blocos_citados_json TEXT NOT NULL,
    nos_citados_json TEXT NOT NULL
);

CREATE TABLE verificacao_blocos (
    verificacao_id TEXT NOT NULL REFERENCES verificacoes(id),
    atom_id TEXT NOT NULL,
    bloco_id TEXT NOT NULL REFERENCES blocos(id),
    PRIMARY KEY (verificacao_id, atom_id, bloco_id)
);

CREATE TABLE verificacao_nos (
    verificacao_id TEXT NOT NULL REFERENCES verificacoes(id),
    atom_id TEXT NOT NULL,
    no_id TEXT NOT NULL REFERENCES nos(id),
    PRIMARY KEY (verificacao_id, atom_id, no_id)
);

-- Índices relacionais para filtros e travessias de grafo
CREATE INDEX idx_unidades_obra_q ON unidades(obra, questao);
CREATE INDEX idx_blocos_unidade ON blocos(unidade_id, ordem);
CREATE INDEX idx_blocos_obra_tipo ON blocos(obra, tipo);
CREATE INDEX idx_nos_tipo_status ON nos(tipo, status);
CREATE INDEX idx_arestas_origem ON arestas(origem, tipo);
CREATE INDEX idx_arestas_destino ON arestas(destino, tipo);
CREATE INDEX idx_conceitos_termos_cid ON conceitos_termos(conceito_id);
CREATE INDEX idx_verif_blocos_bid ON verificacao_blocos(bloco_id);
CREATE INDEX idx_verif_nos_nid ON verificacao_nos(no_id);

-- Índices FTS5 (busca lexical com ranking BM25 e normalização de acentos)
CREATE VIRTUAL TABLE fts_blocos USING fts5(
    bloco_id UNINDEXED,
    obra UNINDEXED,
    tipo UNINDEXED,
    unidade_id UNINDEXED,
    secao,
    texto,
    tokenize='unicode61 remove_diacritics 2'
);

CREATE VIRTUAL TABLE fts_nos USING fts5(
    no_id UNINDEXED,
    tipo UNINDEXED,
    status UNINDEXED,
    titulo,
    enunciado,
    citacao,
    termos,
    incompativeis,
    corpo,
    tokenize='unicode61 remove_diacritics 2'
);

CREATE VIRTUAL TABLE fts_verificacoes USING fts5(
    verificacao_id UNINDEXED,
    veredito_geral UNINDEXED,
    titulo,
    afirmacao_original,
    corpo,
    tokenize='unicode61 remove_diacritics 2'
);
"""


def git_commit_curto(raiz: Path) -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(raiz), "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        return out or "sem-git"
    except Exception:
        return "sem-git"


def limpar_dados(dados: dict) -> dict:
    return {k: val for k, val in dados.items() if not str(k).startswith("__")}


def compilar(raiz: Path = RAIZ, saida: Path = SAIDA_PADRAO, estrito: bool = True) -> dict:
    res = v.verificar(raiz)
    if res["erros"] or (estrito and res["avisos"]):
        msgs = res["erros"] + (res["avisos"] if estrito else [])
        raise RuntimeError(
            f"Compilação abortada: validação falhou ({len(res['erros'])} erro(s), "
            f"{len(res['avisos'])} aviso(s)).\n" + "\n".join(f"  - {m}" for m in msgs[:20])
        )

    saida.mkdir(parents=True, exist_ok=True)
    db_path = saida / "espiritai.db"
    tmp_db = saida / "espiritai.db.tmp"
    if tmp_db.exists():
        tmp_db.unlink()

    con = sqlite3.connect(str(tmp_db))
    try:
        con.executescript(SCHEMA_SQL)

        # --- 1. Camada 0: obras, unidades e blocos ---
        pasta_fontes = raiz / "fontes"
        obras_inseridas: set[str] = set()
        if pasta_fontes.exists():
            for sub in sorted(pasta_fontes.iterdir()):
                if not sub.is_dir() or sub.name == "pdf":
                    continue
                jsonls = sorted(sub.glob("*.jsonl"))
                if not jsonls:
                    continue
                fjson = sub / "fonte.json"
                meta_obra = json.loads(fjson.read_text(encoding="utf-8")) if fjson.exists() else {}
                codigo = meta_obra.get("obra") or sub.name
                con.execute(
                    """
                    INSERT INTO obras(codigo, titulo, autor, traducao, editora, nivel, pdf_sha256, dados_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        codigo,
                        meta_obra.get("titulo") or codigo,
                        meta_obra.get("autor"),
                        meta_obra.get("traducao"),
                        meta_obra.get("editora"),
                        int(meta_obra.get("nivel", 1)),
                        meta_obra.get("pdf_sha256"),
                        json.dumps(meta_obra, ensure_ascii=False),
                    ),
                )
                obras_inseridas.add(codigo)

                for jl in jsonls:
                    for linha in jl.read_text(encoding="utf-8").splitlines():
                        if not linha.strip():
                            continue
                        rec = json.loads(linha)
                        uid = rec["id"]
                        obra = rec.get("obra") or codigo
                        if obra not in obras_inseridas:
                            con.execute(
                                "INSERT INTO obras(codigo, titulo, nivel, dados_json) VALUES (?, ?, 1, '{}')",
                                (obra, obra),
                            )
                            obras_inseridas.add(obra)
                        grupo = rec.get("grupo") or ("questoes" if rec.get("questao") is not None else jl.stem)
                        tipo_item = rec.get("tipo_item") or ("questao" if rec.get("questao") is not None else "texto")
                        secao = rec.get("secao") or rec.get("titulo") or ""
                        con.execute(
                            """
                            INSERT INTO unidades(
                                id, obra, grupo, questao, tipo_item, parte, parte_titulo,
                                capitulo, capitulo_titulo, secao, titulo, paginas_json
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                uid,
                                obra,
                                grupo,
                                rec.get("questao"),
                                tipo_item,
                                rec.get("parte"),
                                rec.get("parte_titulo"),
                                rec.get("capitulo"),
                                rec.get("capitulo_titulo"),
                                rec.get("secao"),
                                rec.get("titulo"),
                                json.dumps(rec.get("paginas_pdf") or [], ensure_ascii=False),
                            ),
                        )
                        for ordem, b in enumerate(rec.get("blocos") or [], start=1):
                            bid = b["id"]
                            btipo = b.get("tipo") or "texto"
                            btexto = b.get("texto") or ""
                            con.execute(
                                """
                                INSERT INTO blocos(id, unidade_id, obra, ordem, tipo, sub, texto, paginas_json)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                                """,
                                (
                                    bid,
                                    uid,
                                    obra,
                                    ordem,
                                    btipo,
                                    b.get("sub"),
                                    btexto,
                                    json.dumps(b.get("paginas_pdf") or [], ensure_ascii=False),
                                ),
                            )
                            con.execute(
                                """
                                INSERT INTO fts_blocos(bloco_id, obra, tipo, unidade_id, secao, texto)
                                VALUES (?, ?, ?, ?, ?, ?)
                                """,
                                (bid, obra, btipo, uid, secao, btexto),
                            )

        # --- 2. Camadas 1–4: nós de conhecimento/ ---
        itens_c, _, _ = v.ler_pasta_md(raiz / "conhecimento", v.EXCLUIR_CONHECIMENTO)
        nos_por_id: dict[str, tuple[dict, str]] = {d["id"]: (d, corpo.strip()) for _, d, corpo in itens_c}

        for ident, (d, corpo) in sorted(nos_por_id.items()):
            arq_rel = d["__arquivo__"].relative_to(raiz).as_posix()
            dados_limpos = limpar_dados(d)
            nivel = v.nivel_de_no(d)
            con.execute(
                """
                INSERT INTO nos(
                    id, tipo, status, scope, nivel_autoridade, titulo, enunciado,
                    voz, modalidade, polaridade, citacao, arquivo, corpo_md, dados_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ident,
                    d.get("type"),
                    d.get("status"),
                    d.get("scope"),
                    nivel,
                    d.get("title") or ident,
                    d.get("enunciado"),
                    d.get("voz"),
                    d.get("modalidade"),
                    d.get("polaridade"),
                    d.get("citacao"),
                    arq_rel,
                    corpo,
                    json.dumps(dados_limpos, ensure_ascii=False),
                ),
            )

            # Termos populares / definições de Conceito
            termos_fts: list[str] = []
            if d.get("type") == "Conceito":
                con.execute(
                    "INSERT INTO conceitos_termos(conceito_id, termo, origem_termo) VALUES (?, ?, 'titulo')",
                    (ident, d.get("title") or ident),
                )
                for tp in d.get("termos_populares") or []:
                    con.execute(
                        "INSERT INTO conceitos_termos(conceito_id, termo, origem_termo) VALUES (?, ?, 'termo_popular')",
                        (ident, str(tp)),
                    )
                    termos_fts.append(str(tp))
                for campo in ("sentido_vulgar", "sentido_doutrinario"):
                    if d.get(campo):
                        termos_fts.append(str(d[campo]))
                for al in d.get("alertas_de_uso") or []:
                    termos_fts.append(str(al))

            # Teses incompatíveis de Princípio
            incomp_fts: list[str] = []
            if d.get("type") == "Principio":
                for item in d.get("incompativel_com") or []:
                    con.execute(
                        """
                        INSERT INTO principios_incompativeis(principio_id, tese, tipo_incompatibilidade, nota)
                        VALUES (?, ?, ?, ?)
                        """,
                        (ident, item["tese"], item["tipo"], item.get("nota")),
                    )
                    incomp_fts.append(item["tese"])
                    if item.get("nota"):
                        incomp_fts.append(item["nota"])

            con.execute(
                """
                INSERT INTO fts_nos(no_id, tipo, status, titulo, enunciado, citacao, termos, incompativeis, corpo)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ident,
                    d.get("type"),
                    d.get("status"),
                    d.get("title") or "",
                    d.get("enunciado") or "",
                    d.get("citacao") or "",
                    " | ".join(termos_fts),
                    " | ".join(incomp_fts),
                    corpo,
                ),
            )

        # --- 3. Arestas do grafo de conhecimento ---
        arestas_grafo: list[dict] = []
        blocos_por_no: dict[str, list[str]] = {}

        def add_aresta(origem: str, destino: str, tipo: str, camada: str, nota: str | None = None):
            con.execute(
                "INSERT INTO arestas(origem, destino, tipo, destino_camada, nota) VALUES (?, ?, ?, ?, ?)",
                (origem, destino, tipo, camada, nota),
            )
            if camada == "no":
                arestas_grafo.append({"origem": origem, "destino": destino, "tipo": tipo, "nota": nota})
            else:
                blocos_por_no.setdefault(origem, []).append(destino)

        for ident, (d, _) in sorted(nos_por_id.items()):
            for dep in d.get("depends_on") or []:
                add_aresta(ident, dep, "depends_on", "no")
            for sup in d.get("suporte") or []:
                add_aresta(ident, sup, "suporte", "no")
            for cid in d.get("conceitos") or []:
                add_aresta(ident, cid, "usa_conceito", "no")
            for tid in d.get("derivavel_de") or []:
                add_aresta(ident, tid, "derivavel_de", "no")
            for r in d.get("relacoes") or []:
                add_aresta(ident, r["alvo"], r["tipo"], "no", r.get("nota"))

            # Ligações com blocos da Camada 0
            bids: list[str] = []
            if d.get("type") == "Proposicao" and isinstance(d.get("fonte"), dict):
                bids.extend(v.extrair_blocos_proposicao(d["fonte"]))
            for b in d.get("blocos_referencia") or []:
                if b not in bids:
                    bids.append(b)
            for bid in bids:
                add_aresta(ident, bid, "cita_bloco", "bloco")

        # --- 4. Camada 5: verificacoes/ ---
        itens_v, _, _ = v.ler_pasta_md(raiz / "verificacoes", v.EXCLUIR_VERIFICACOES)
        for _, d, corpo in sorted(itens_v, key=lambda x: x[1]["id"]):
            vid = d["id"]
            arq_rel = d["__arquivo__"].relative_to(raiz).as_posix()
            titulo = d.get("titulo") or d.get("title") or vid
            con.execute(
                """
                INSERT INTO verificacoes(
                    id, titulo, data, veredito_geral, confianca, cobertura_completa,
                    afirmacao_original, formulacao_caridosa, base_consultada_json,
                    obras_faltantes_json, arquivo, corpo_md, dados_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    vid,
                    titulo,
                    str(d.get("data")),
                    d["veredito_geral"],
                    d["confianca"],
                    1 if d.get("cobertura_completa") else 0,
                    d["afirmacao_original"],
                    d.get("formulacao_caridosa"),
                    json.dumps(d.get("base_consultada") or [], ensure_ascii=False),
                    json.dumps(d.get("obras_faltantes_relevantes") or [], ensure_ascii=False),
                    arq_rel,
                    corpo.strip(),
                    json.dumps(limpar_dados(d), ensure_ascii=False),
                ),
            )
            con.execute(
                """
                INSERT INTO fts_verificacoes(verificacao_id, veredito_geral, titulo, afirmacao_original, corpo)
                VALUES (?, ?, ?, ?, ?)
                """,
                (vid, d["veredito_geral"], titulo, d["afirmacao_original"], corpo.strip()),
            )
            for a in d.get("afirmacoes_atomicas") or []:
                aid = a["id"]
                bcits = a.get("blocos_citados") or []
                ncits = a.get("nos_citados") or []
                con.execute(
                    """
                    INSERT INTO afirmacoes_atomicas(
                        verificacao_id, atom_id, enunciado, tipo, veredito, confianca,
                        blocos_citados_json, nos_citados_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        vid, aid, a["enunciado"], a["tipo"], a["veredito"], a["confianca"],
                        json.dumps(bcits, ensure_ascii=False),
                        json.dumps(ncits, ensure_ascii=False),
                    ),
                )
                for bid in dict.fromkeys(bcits):
                    con.execute(
                        "INSERT INTO verificacao_blocos(verificacao_id, atom_id, bloco_id) VALUES (?, ?, ?)",
                        (vid, aid, bid),
                    )
                for nid in dict.fromkeys(ncits):
                    con.execute(
                        "INSERT INTO verificacao_nos(verificacao_id, atom_id, no_id) VALUES (?, ?, ?)",
                        (vid, aid, nid),
                    )

        # --- 5. Metadados do build e estatísticas ---
        totais = {
            "obras": con.execute("SELECT COUNT(*) FROM obras").fetchone()[0],
            "unidades": con.execute("SELECT COUNT(*) FROM unidades").fetchone()[0],
            "blocos": con.execute("SELECT COUNT(*) FROM blocos").fetchone()[0],
            "nos": con.execute("SELECT COUNT(*) FROM nos").fetchone()[0],
            "arestas": con.execute("SELECT COUNT(*) FROM arestas").fetchone()[0],
            "verificacoes": con.execute("SELECT COUNT(*) FROM verificacoes").fetchone()[0],
        }
        agora = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
        commit = git_commit_curto(raiz)
        metas = {
            "versao_esquema": VERSAO_ESQUEMA,
            "compilado_em": agora,
            "git_commit": commit,
            **{f"total_{k}": str(val) for k, val in totais.items()},
        }
        con.executemany("INSERT INTO meta_build(chave, valor) VALUES (?, ?)", metas.items())
        con.execute("INSERT INTO fts_blocos(fts_blocos) VALUES ('optimize')")
        con.execute("INSERT INTO fts_nos(fts_nos) VALUES ('optimize')")
        con.execute("INSERT INTO fts_verificacoes(fts_verificacoes) VALUES ('optimize')")
        con.commit()
    finally:
        con.close()

    tmp_db.replace(db_path)

    # --- 6. Exportar build/grafo.json para o frontend ---
    nos_grafo = []
    for ident, (d, _) in sorted(nos_por_id.items()):
        nos_grafo.append({
            "id": ident,
            "tipo": d.get("type"),
            "status": d.get("status"),
            "scope": d.get("scope"),
            "nivel": v.nivel_de_no(d),
            "titulo": d.get("title") or ident,
            "enunciado": d.get("enunciado"),
            "blocos_ids": blocos_por_no.get(ident, []),
        })
    grafo_path = saida / "grafo.json"
    grafo_path.write_text(
        json.dumps(
            {
                "meta": {
                    "versao_esquema": VERSAO_ESQUEMA,
                    "compilado_em": agora,
                    "git_commit": commit,
                    "totais": totais,
                },
                "nos": nos_grafo,
                "arestas": arestas_grafo,
            },
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

    return {
        "db": db_path,
        "grafo": grafo_path,
        "bytes_db": db_path.stat().st_size,
        "bytes_grafo": grafo_path.stat().st_size,
        "totais": totais,
        "commit": commit,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--saida", type=Path, default=SAIDA_PADRAO, help="diretório de saída (padrão: build/)")
    ap.add_argument("--sem-estrito", action="store_true", help="permite compilar mesmo com avisos")
    args = ap.parse_args()

    try:
        info = compilar(RAIZ, args.saida, estrito=not args.sem_estrito)
    except RuntimeError as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1

    t = info["totais"]
    print("EspiritAI compilado com sucesso.")
    print(f"  Banco SQLite: {info['db']} ({info['bytes_db'] / 1024:.1f} KB)")
    print(f"  Grafo JSON:   {info['grafo']} ({info['bytes_grafo'] / 1024:.1f} KB)")
    print(
        f"  Conteúdo:     {t['obras']} obra(s), {t['unidades']} unidades, {t['blocos']} blocos | "
        f"{t['nos']} nós, {t['arestas']} arestas | {t['verificacoes']} verificações"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
