#!/usr/bin/env python3
"""Baixa os PDFs oficiais da FEB (febnet.org.br) das obras de Allan Kardec e da Revista Espírita.

Salva em ``fontes/pdf/kardec/`` e ``fontes/pdf/revista-espirita/`` (pasta ignorada
pelo git) e atualiza ``fontes/catalogo.json`` com metadados, URL oficial e SHA-256.

Uso:
    python3 ferramentas/baixar_fontes.py [--so-pentateuco] [--forcar]
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DIR_PDF = RAIZ / "fontes" / "pdf"
CATALOGO_SAIDA = RAIZ / "fontes" / "catalogo.json"

FEB_NOV = "https://febnet.org.br/wp-content/uploads/2025/11/"
FEB_DEZ = "https://febnet.org.br/wp-content/uploads/2025/12/"

# (codigo, grupo, nivel, titulo, tradutor, rel_local, urls_candidatas)
OBRAS = [
    # Pentateuco — Nível 1 (obras básicas oficiais FEB)
    ("LE", "pentateuco", 1, "O Livro dos Espíritos", "Guillon Ribeiro (FEB)",
     "kardec/LE_O_Livro_dos_Espiritos.pdf", [FEB_NOV + "WEB-Livro-dos-Espiritos-Guillon.pdf"]),
    ("LM", "pentateuco", 1, "O Livro dos Médiuns", "Guillon Ribeiro (FEB)",
     "kardec/LM_O_Livro_dos_Mediuns.pdf", [FEB_NOV + "WEB-Livro-dos-Mediuns-Guillon.pdf"]),
    ("ESE", "pentateuco", 1, "O Evangelho segundo o Espiritismo", "Guillon Ribeiro (FEB)",
     "kardec/ESE_O_Evangelho_Segundo_o_Espiritismo.pdf", [FEB_NOV + "WEB-O-evangelho-edicao-historica-Guillon.pdf"]),
    ("CI", "pentateuco", 1, "O Céu e o Inferno", "Manuel Justiniano Quintão (FEB)",
     "kardec/CI_O_Ceu_e_o_Inferno.pdf", [FEB_NOV + "WEB-O-Ceu-e-o-inferno-Quintao.pdf"]),
    ("AG", "pentateuco", 1, "A Gênese", "Guillon Ribeiro (FEB)",
     "kardec/AG_A_Genese.pdf", [FEB_NOV + "WEB-A-Genese-Guillon.pdf"]),
    # Obras complementares de Allan Kardec (apoio do Codificador — FEB)
    ("OP", "kardec_apoio", 1, "Obras Póstumas", "Guillon Ribeiro (FEB)",
     "kardec/OP_Obras_Postumas.pdf", [FEB_NOV + "WEB-Obras-Postumas-Guillon.pdf"]),
    ("QEE", "kardec_apoio", 1, "O que é o Espiritismo", "FEB",
     "kardec/QEE_O_que_e_o_Espiritismo.pdf", [FEB_NOV + "WEB-O-Que-e-o-Espiritismo.pdf"]),
    # Revista Espírita (1858–1869 + Índice Geral — FEB)
    ("RE-INDICE", "revista_espirita", 1, "Revista Espírita 1858–1869 — Índice Geral", "FEB",
     "revista-espirita/RE_Indice_Geral.pdf", [FEB_NOV + "Revista-Espirita-Indice-Geral.pdf"]),
    ("RE-1858", "revista_espirita", 1, "Revista Espírita — Ano I (1858)", "Evandro Noleto Bezerra (FEB)",
     "revista-espirita/RE_1858.pdf", [FEB_NOV + "Revista-Espirita-Ano-I-1858.pdf"]),
    ("RE-1859", "revista_espirita", 1, "Revista Espírita — Ano II (1859)", "Evandro Noleto Bezerra (FEB)",
     "revista-espirita/RE_1859.pdf", [FEB_DEZ + "Revista-Espirita-Ano-II-1859.pdf"]),
    ("RE-1860", "revista_espirita", 1, "Revista Espírita — Ano III (1860)", "Evandro Noleto Bezerra (FEB)",
     "revista-espirita/RE_1860.pdf", [FEB_DEZ + "Revista-Espirita-Ano-III-1860.pdf"]),
    ("RE-1861", "revista_espirita", 1, "Revista Espírita — Ano IV (1861)", "Evandro Noleto Bezerra (FEB)",
     "revista-espirita/RE_1861.pdf", [FEB_DEZ + "Revista-Espirita-Ano-IV-1861.pdf"]),
    ("RE-1862", "revista_espirita", 1, "Revista Espírita — Ano V (1862)", "Evandro Noleto Bezerra (FEB)",
     "revista-espirita/RE_1862.pdf", [FEB_DEZ + "Revista-Espirita-Ano-V-1862.pdf"]),
    ("RE-1863", "revista_espirita", 1, "Revista Espírita — Ano VI (1863)", "Evandro Noleto Bezerra (FEB)",
     "revista-espirita/RE_1863.pdf", [FEB_DEZ + "Revista-Espirita-Ano-VI-1863.pdf"]),
    ("RE-1864", "revista_espirita", 1, "Revista Espírita — Ano VII (1864)", "Evandro Noleto Bezerra (FEB)",
     "revista-espirita/RE_1864.pdf", [FEB_DEZ + "Revista-Espirita-Ano-VII-1864.pdf"]),
    ("RE-1865", "revista_espirita", 1, "Revista Espírita — Ano VIII (1865)", "Evandro Noleto Bezerra (FEB)",
     "revista-espirita/RE_1865.pdf", [FEB_DEZ + "Revista-Espirita-Ano-VIII-1865.pdf"]),
    ("RE-1866", "revista_espirita", 1, "Revista Espírita — Ano IX (1866)", "Evandro Noleto Bezerra (FEB)",
     "revista-espirita/RE_1866.pdf", [FEB_DEZ + "Revista-Espirita-Ano-IX-1866.pdf"]),
    ("RE-1867", "revista_espirita", 1, "Revista Espírita — Ano X (1867)", "Evandro Noleto Bezerra (FEB)",
     "revista-espirita/RE_1867.pdf", [FEB_DEZ + "Revista-Espirita-Ano-X-1867.pdf", FEB_NOV + "Revista-Espirita-Ano-X-1867.pdf"]),
    ("RE-1868", "revista_espirita", 1, "Revista Espírita — Ano XI (1868)", "Evandro Noleto Bezerra (FEB)",
     "revista-espirita/RE_1868.pdf", [FEB_DEZ + "Revista-Espirita-Ano-XI-1868.pdf", FEB_NOV + "Revista-Espirita-Ano-XI-1868.pdf"]),
    ("RE-1869", "revista_espirita", 1, "Revista Espírita — Ano XII (1869)", "Evandro Noleto Bezerra (FEB)",
     "revista-espirita/RE_1869.pdf", [FEB_DEZ + "Revista-Espirita-Ano-XII-1869.pdf", FEB_NOV + "Revista-Espirita-Ano-XII-1869.pdf"]),
]


def baixar(urls: list[str], destino: Path) -> str:
    destino.parent.mkdir(parents=True, exist_ok=True)
    ultimo_erro = None
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (EspiritAI)"})
            with urllib.request.urlopen(req, timeout=90) as resp:
                dados = resp.read()
            if not dados.startswith(b"%PDF"):
                raise ValueError(f"Conteúdo não parece PDF (início: {dados[:20]!r})")
            tmp = destino.with_suffix(".part")
            tmp.write_bytes(dados)
            tmp.replace(destino)
            return url
        except Exception as exc:
            ultimo_erro = exc
    raise RuntimeError(f"Falha ao baixar {urls}: {ultimo_erro}")


def sha256_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(65536), b""):
            h.update(bloco)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--so-pentateuco", action="store_true", help="baixar apenas as 5 obras básicas")
    ap.add_argument("--forcar", action="store_true", help="rebaixar mesmo se o arquivo já existir")
    args = ap.parse_args()

    selecao = [o for o in OBRAS if not args.so_pentateuco or o[1] == "pentateuco"]
    registros_mapa = {}
    falhas = []

    def processar(item):
        codigo, grupo, nivel, titulo, tradutor, rel_local, urls = item
        destino = DIR_PDF / rel_local
        if destino.exists() and not args.forcar:
            status = "ja_existia"
            url_usada = urls[0]
        else:
            url_usada = baixar(urls, destino)
            status = "baixado"
        tam = destino.stat().st_size
        sha = sha256_arquivo(destino)
        return codigo, status, tam, rel_local, {
            "codigo": codigo,
            "grupo": grupo,
            "nivel": nivel,
            "titulo": titulo,
            "tradutor_previsto": tradutor,
            "arquivo_local": f"fontes/pdf/{rel_local}",
            "url_origem": url_usada,
            "bytes": tam,
            "sha256": sha,
        }

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futuros = {pool.submit(processar, item): item for item in selecao}
        for fut in concurrent.futures.as_completed(futuros):
            item = futuros[fut]
            codigo = item[0]
            try:
                _, status, tam, rel_local, reg = fut.result()
                print(f"[OK] {codigo:10s} ({status:10s}) {tam/1024/1024:5.2f} MB  -> {rel_local}", flush=True)
                registros_mapa[codigo] = reg
            except Exception as exc:
                print(f"[ERRO] {codigo:10s}: {exc}", file=sys.stderr, flush=True)
                falhas.append((codigo, str(exc)))

    registros = [registros_mapa[o[0]] for o in selecao if o[0] in registros_mapa]
    CATALOGO_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    CATALOGO_SAIDA.write_text(
        json.dumps(
            {
                "origem": "https://febnet.org.br/downloads-categorias/",
                "nota": "Downloads oficiais da Federação Espírita Brasileira (FEB).",
                "total_baixados": len(registros),
                "obras": registros,
            },
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )
    print(f"\nCatálogo salvo em {CATALOGO_SAIDA.relative_to(RAIZ)} ({len(registros)}/{len(selecao)} OK).")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
