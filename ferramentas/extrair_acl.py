#!/usr/bin/env python3
"""Extrai *A Caminho da Luz* (Emmanuel / Chico Xavier, Nível 2) para a Camada 0 do EspiritAI.

Usa ``pdftotext -bbox-layout`` para separar cabeçalhos correntes, numeração de
página, rodapés, títulos de capítulo (I–XXV), subseções em caixa alta e
parágrafos (identados em x ≈ 125 pt vs. continuação em x ≈ 90 pt).

Gera em ``fontes/ACL/`` no mesmo contrato de ``fontes/OP/`` e ``fontes/LM/``:
  * ``fonte.json``       – metadados da obra, edição FEB, autoria e SHA-256 (nivel: 2);
  * ``estrutura.json``   – capítulos e seções extraídos;
  * ``acl.jsonl``        – unidades principais (Cap. I–XXV por seção);
  * ``textos.jsonl``     – textos auxiliares (Antelóquio, Introdução, Conclusão, rodapés);
  * ``itens/<ID>.md``    – uma unidade por arquivo Markdown com frontmatter YAML;
  * ``textos/*.md``      – textos auxiliares em Markdown;
  * ``relatorio.txt``    – estatísticas, sequência de capítulos/seções e anomalias.

Uso:
    python3 ferramentas/extrair_acl.py [--pdf CAMINHO]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PDF_PADRAO = RAIZ / "fontes" / "pdf" / "complementares" / "acaminhodaluz.pdf"
DIR_SAIDA = RAIZ / "fontes" / "ACL"

NS = {"x": "http://www.w3.org/1999/xhtml"}
BAD_XML_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
ROMANO_RE = re.compile(r"^[IVXL]+$")
PALAVRA_HIFEN_FIM_RE = re.compile(r"([A-Za-zÀ-ÿ]+)-$")
PALAVRA_INICIO_RE = re.compile(r"^([A-Za-zÀ-ÿ]+)")
SEPARADOR_RE = re.compile(r"^[_\-—–\s]{5,}$")
ASSINATURA_RE = re.compile(r"^EMMANUEL$")

ENCLITICOS = {
    "se", "me", "te", "lhe", "lhes", "nos", "vos",
    "o", "a", "os", "as", "lo", "la", "los", "las", "no", "na", "nas",
}
PREFIXOS_HIFEN = {
    "bem", "mal", "auto", "anti", "ex", "pré", "pós", "pró", "não",
    "semi", "sub", "vice", "recém", "grão", "guarda", "livre", "sócio",
    "supra", "ultra", "extra", "intra", "inter", "contra", "sobre",
    "pseudo", "neo", "proto", "pan", "macro", "micro",
    "franco", "luso", "greco", "anglo", "aero", "eletro", "psico",
    "árabe", "indo", "russo", "sino", "afro", "ibero", "latino",
}

ROMANO_VAL = {"I": 1, "V": 5, "X": 10, "L": 50}


def romano_para_int(s: str) -> int:
    total = 0
    prev = 0
    for ch in reversed(s):
        v = ROMANO_VAL[ch]
        total += -v if v < prev else v
        prev = v
    return total


def sha256_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def limpar_espacos(txt: str) -> str:
    return re.sub(r"\s+", " ", txt).strip()


def juntar_linhas(linhas: list[str]) -> str:
    """Une linhas de um parágrafo tratando hifenizações de fim de linha."""
    if not linhas:
        return ""
    acc = linhas[0].strip()
    for prox in linhas[1:]:
        p = prox.strip()
        if not p:
            continue
        m_fim = PALAVRA_HIFEN_FIM_RE.search(acc)
        m_ini = PALAVRA_INICIO_RE.match(p)
        if m_fim and m_ini:
            w_fim = m_fim.group(1).lower()
            w_ini = m_ini.group(1).lower()
            if w_ini in ENCLITICOS or w_fim in PREFIXOS_HIFEN:
                acc = acc + p
            else:
                acc = acc[:-1] + p
        else:
            acc = f"{acc} {p}"
    return limpar_espacos(acc)


def eh_subsecao(txt: str, x0: float, h: float) -> bool:
    if not (10.3 <= h <= 12.2):
        return False
    if x0 < 130.0:
        return False
    limpo = limpar_espacos(txt)
    if len(limpo) < 4 or len(limpo) > 90:
        return False
    if ASSINATURA_RE.match(limpo) or limpo.startswith("(") or limpo.startswith("(*)"):
        return False
    if re.search(r"[a-zà-öø-ÿ]", limpo):
        return False
    if not re.search(r"[A-ZÀ-ÖØ-Ý]{3,}", limpo):
        return False
    return True


@dataclass
class LinhaPDF:
    pagina: int
    x0: float
    y0: float
    h: float
    texto: str


@dataclass
class SecaoBuf:
    capitulo: int | None
    capitulo_titulo: str
    secao_idx: int
    secao_titulo: str | None
    grupo: str  # "itens" | "textos"
    unidade_id: str
    tipo_item: str
    paginas: set[int] = field(default_factory=set)
    paragrafos: list[tuple[list[str], set[int], str]] = field(default_factory=list)
    _linhas_atuais: list[str] = field(default_factory=list)
    _paginas_atuais: set[int] = field(default_factory=set)
    _tipo_atual: str = "mensagem"

    def fechar_paragrafo(self) -> None:
        if self._linhas_atuais:
            self.paragrafos.append(
                (list(self._linhas_atuais), set(self._paginas_atuais), self._tipo_atual)
            )
            self._linhas_atuais.clear()
            self._paginas_atuais.clear()
            self._tipo_atual = "mensagem"

    def iniciar_paragrafo(self, texto: str, pagina: int, tipo: str = "mensagem") -> None:
        self.fechar_paragrafo()
        self._linhas_atuais = [texto]
        self._paginas_atuais = {pagina}
        self._tipo_atual = tipo
        self.paginas.add(pagina)

    def continuar_paragrafo(self, texto: str, pagina: int) -> None:
        if not self._linhas_atuais:
            self.iniciar_paragrafo(texto, pagina)
            return
        self._linhas_atuais.append(texto)
        self._paginas_atuais.add(pagina)
        self.paginas.add(pagina)


def extrair_linhas_pdf(pdf_path: Path) -> tuple[list[LinhaPDF], int]:
    if not shutil.which("pdftotext"):
        raise RuntimeError("pdftotext não encontrado no sistema.")
    proc = subprocess.run(
        ["pdftotext", "-bbox-layout", str(pdf_path), "-"],
        check=True,
        capture_output=True,
    )
    xml_bytes = proc.stdout.decode("utf-8", errors="replace")
    xml_bytes = BAD_XML_RE.sub("", xml_bytes)
    root = ET.fromstring(xml_bytes)
    pages = root.findall(".//x:page", NS)
    linhas: list[LinhaPDF] = []
    for p_idx, page in enumerate(pages, start=1):
        for block in page.findall("x:flow/x:block", NS):
            for line in block.findall("x:line", NS):
                words = [w.text for w in line.findall("x:word", NS) if w.text]
                if not words:
                    continue
                x0 = float(line.attrib["xMin"])
                y0 = float(line.attrib["yMin"])
                y1 = float(line.attrib["yMax"])
                texto = limpar_espacos(" ".join(words))
                if not texto:
                    continue
                linhas.append(LinhaPDF(pagina=p_idx, x0=x0, y0=y0, h=y1 - y0, texto=texto))
    return linhas, len(pages)


def processar(pdf_path: Path, saida_dir: Path) -> dict:
    linhas, total_paginas = extrair_linhas_pdf(pdf_path)

    # Agrupar por página para filtrar cabeçalhos e separar notas de rodapé
    por_pagina: dict[int, list[LinhaPDF]] = {}
    for ln in linhas:
        if ln.pagina < 9:
            continue
        if ln.y0 < 100.0:
            # Cabeçalho corrente / número da página
            continue
        por_pagina.setdefault(ln.pagina, []).append(ln)

    unidades: list[SecaoBuf] = []
    rodapes: list[tuple[int, str]] = []
    atual: SecaoBuf | None = None
    cap_num: int | None = None
    cap_titulo = ""
    aguarda_titulo_cap = False
    sec_counter = 0

    def push_unidade(u: SecaoBuf) -> SecaoBuf:
        nonlocal atual
        if atual is not None:
            atual.fechar_paragrafo()
        unidades.append(u)
        atual = u
        return u

    for p_idx in sorted(por_pagina):
        p_linhas = sorted(por_pagina[p_idx], key=lambda x: (round(x.y0, 1), x.x0))
        em_rodape = False
        linhas_rodape_buf: list[str] = []

        i = 0
        while i < len(p_linhas):
            ln = p_linhas[i]
            txt = ln.texto

            if em_rodape:
                if ln.h < 10.6:
                    linhas_rodape_buf.append(txt)
                    i += 1
                    continue
                em_rodape = False

            if SEPARADOR_RE.match(txt):
                # Verifica se há linhas de rodapé abaixo
                abaixo = [x for x in p_linhas[i + 1:] if x.h < 10.6]
                if abaixo:
                    em_rodape = True
                    i += 1
                    continue
                i += 1
                continue

            # Início de Antelóquio / Introdução / Conclusão
            if ln.h >= 13.5 and txt in ("Antelóquio", "Introdução", "Conclusão"):
                cap_num = None
                cap_titulo = txt
                sec_counter = 0
                aguarda_titulo_cap = False
                slug = {"Antelóquio": "anteloquio", "Introdução": "introducao", "Conclusão": "conclusao"}[txt]
                push_unidade(
                    SecaoBuf(
                        capitulo=None,
                        capitulo_titulo=txt,
                        secao_idx=0,
                        secao_titulo=None,
                        grupo="textos",
                        unidade_id=f"ACL-{slug}",
                        tipo_item=slug,
                    )
                )
                i += 1
                continue

            # Início de Capítulo (I–XXV)
            if ln.h >= 13.5 and ROMANO_RE.match(txt):
                cap_num = romano_para_int(txt)
                cap_titulo = ""
                sec_counter = 0
                aguarda_titulo_cap = True
                i += 1
                continue

            if aguarda_titulo_cap and ln.h >= 13.0:
                cap_titulo = f"{cap_titulo} {txt}".strip()
                i += 1
                continue

            if aguarda_titulo_cap:
                aguarda_titulo_cap = False
                if eh_subsecao(txt, ln.x0, ln.h):
                    sec_titulo = txt
                    while i + 1 < len(p_linhas):
                        nxt = p_linhas[i + 1]
                        if (nxt.y0 - p_linhas[i].y0) <= 28.0 and eh_subsecao(nxt.texto, nxt.x0, nxt.h):
                            sec_titulo = f"{sec_titulo} {nxt.texto}".strip()
                            i += 1
                        else:
                            break
                    sec_counter += 1
                    push_unidade(
                        SecaoBuf(
                            capitulo=cap_num,
                            capitulo_titulo=cap_titulo,
                            secao_idx=sec_counter,
                            secao_titulo=sec_titulo,
                            grupo="itens",
                            unidade_id=f"ACL-c{cap_num:02d}-s{sec_counter:02d}",
                            tipo_item="secao",
                        )
                    )
                    i += 1
                    continue
                # Capítulo sem subseção explícita no início (ex.: Cap. XXV)
                sec_counter += 1
                push_unidade(
                    SecaoBuf(
                        capitulo=cap_num,
                        capitulo_titulo=cap_titulo,
                        secao_idx=sec_counter,
                        secao_titulo=None,
                        grupo="itens",
                        unidade_id=f"ACL-c{cap_num:02d}-s{sec_counter:02d}",
                        tipo_item="secao",
                    )
                )

            if atual is None:
                i += 1
                continue

            # Subseção em caixa alta dentro de capítulo (mesclando títulos em 2 linhas)
            if atual.grupo == "itens" and eh_subsecao(txt, ln.x0, ln.h):
                sec_titulo = txt
                while i + 1 < len(p_linhas):
                    nxt = p_linhas[i + 1]
                    if (nxt.y0 - p_linhas[i].y0) <= 28.0 and eh_subsecao(nxt.texto, nxt.x0, nxt.h):
                        sec_titulo = f"{sec_titulo} {nxt.texto}".strip()
                        i += 1
                    else:
                        break
                sec_counter += 1
                push_unidade(
                    SecaoBuf(
                        capitulo=cap_num,
                        capitulo_titulo=cap_titulo,
                        secao_idx=sec_counter,
                        secao_titulo=sec_titulo,
                        grupo="itens",
                        unidade_id=f"ACL-c{cap_num:02d}-s{sec_counter:02d}",
                        tipo_item="secao",
                    )
                )
                i += 1
                continue

            # Assinatura de Emmanuel ou data de psicografia
            if ASSINATURA_RE.match(txt) and ln.x0 >= 250.0:
                atual.iniciar_paragrafo(txt, p_idx, tipo="assinatura")
                atual.fechar_paragrafo()
                i += 1
                continue

            if txt.startswith("(Mensagem recebida em"):
                atual.iniciar_paragrafo(txt, p_idx, tipo="nota")
                atual.fechar_paragrafo()
                i += 1
                continue

            # Parágrafo novo (primeira linha identada em x ≈ 125 pt) vs continuação (x ≈ 90 pt)
            if ln.x0 >= 112.0:
                atual.iniciar_paragrafo(txt, p_idx, tipo="mensagem")
            else:
                atual.continuar_paragrafo(txt, p_idx)
            i += 1

        if linhas_rodape_buf:
            rodapes.append((p_idx, juntar_linhas(linhas_rodape_buf)))

    if atual is not None:
        atual.fechar_paragrafo()

    # Preparar diretórios de saída
    itens_dir = saida_dir / "itens"
    textos_dir = saida_dir / "textos"
    if saida_dir.exists():
        shutil.rmtree(saida_dir)
    itens_dir.mkdir(parents=True, exist_ok=True)
    textos_dir.mkdir(parents=True, exist_ok=True)

    registros_itens: list[dict] = []
    registros_textos: list[dict] = []
    estrutura_caps: dict[int, dict] = {}
    anomalias: list[str] = []
    total_blocos = 0

    for u in unidades:
        blocos = []
        for b_idx, (linhas_p, pags_p, tipo_b) in enumerate(u.paragrafos, start=1):
            texto_b = juntar_linhas(linhas_p)
            if not texto_b:
                continue
            blocos.append({
                "id": f"{u.unidade_id}-{b_idx}",
                "tipo": tipo_b,
                "sub": None,
                "texto": texto_b,
                "paginas_pdf": sorted(pags_p),
            })
        if not blocos:
            anomalias.append(f"Unidade vazia ignorada: {u.unidade_id}")
            continue
        total_blocos += len(blocos)

        rec = {
            "id": u.unidade_id,
            "obra": "ACL",
            "grupo": u.grupo,
            "questao": None,
            "tipo_item": u.tipo_item,
            "parte": None,
            "parte_titulo": None,
            "capitulo": u.capitulo,
            "capitulo_titulo": u.capitulo_titulo,
            "secao": u.secao_titulo,
            "titulo": u.secao_titulo or u.capitulo_titulo,
            "paginas_pdf": sorted(u.paginas),
            "traducao": None,
            "blocos": blocos,
        }

        if u.grupo == "itens":
            registros_itens.append(rec)
            if u.capitulo is not None:
                cap_entry = estrutura_caps.setdefault(
                    u.capitulo,
                    {"capitulo": u.capitulo, "titulo": u.capitulo_titulo, "secoes": []},
                )
                cap_entry["secoes"].append({
                    "id": u.unidade_id,
                    "secao": u.secao_titulo,
                    "blocos": len(blocos),
                    "paginas_pdf": sorted(u.paginas),
                })
        else:
            registros_textos.append(rec)

        # Escrever Markdown legível
        md_path = (itens_dir if u.grupo == "itens" else textos_dir) / f"{u.unidade_id}.md"
        fm_lines = [
            "---",
            f"id: {u.unidade_id}",
            "obra: ACL",
            "nivel: 2",
            f"tipo_item: {u.tipo_item}",
        ]
        if u.capitulo is not None:
            fm_lines.append(f"capitulo: {u.capitulo}")
        fm_lines.append(f'capitulo_titulo: "{u.capitulo_titulo.replace(chr(34), chr(39))}"')
        if u.secao_titulo:
            fm_lines.append(f'secao: "{u.secao_titulo.replace(chr(34), chr(39))}"')
        fm_lines.append(f"paginas_pdf: {sorted(u.paginas)}")
        fm_lines.append("---")
        titulo_md = f"{u.unidade_id} — {u.capitulo_titulo}" + (f" · {u.secao_titulo}" if u.secao_titulo else "")
        body_lines = [f"\n# {titulo_md}\n"]
        for bl in blocos:
            body_lines.append(f"<!-- {bl['id']} ({bl['tipo']}) -->\n{bl['texto']}\n")
        md_path.write_text("\n".join(fm_lines) + "\n" + "\n".join(body_lines), encoding="utf-8")

    # Rodapés como texto auxiliar consolidado
    if rodapes:
        blocos_rod = [
            {
                "id": f"ACL-rodapes-{idx}",
                "tipo": "nota",
                "sub": None,
                "texto": txt,
                "paginas_pdf": [pg],
            }
            for idx, (pg, txt) in enumerate(rodapes, start=1)
        ]
        total_blocos += len(blocos_rod)
        registros_textos.append({
            "id": "ACL-rodapes",
            "obra": "ACL",
            "grupo": "textos",
            "questao": None,
            "tipo_item": "rodapes",
            "parte": None,
            "parte_titulo": None,
            "capitulo": None,
            "capitulo_titulo": "Notas de rodapé",
            "secao": None,
            "titulo": "Notas de rodapé",
            "paginas_pdf": sorted({pg for pg, _ in rodapes}),
            "traducao": None,
            "blocos": blocos_rod,
        })
        (textos_dir / "ACL-rodapes.md").write_text(
            "---\nid: ACL-rodapes\nobra: ACL\nnivel: 2\ntipo_item: rodapes\n---\n\n# ACL-rodapes — Notas de rodapé\n\n"
            + "\n\n".join(f"<!-- {b['id']} (p. {b['paginas_pdf'][0]}) -->\n{b['texto']}" for b in blocos_rod)
            + "\n",
            encoding="utf-8",
        )

    # Verificar sequência de capítulos 1..25
    caps_presentes = sorted(estrutura_caps.keys())
    if caps_presentes != list(range(1, 26)):
        anomalias.append(f"Capítulos esperados 1..25; encontrados: {caps_presentes}")

    sha = sha256_arquivo(pdf_path)
    fonte_meta = {
        "obra": "ACL",
        "nivel": 2,
        "titulo": "A Caminho da Luz",
        "subtitulo": "História da Civilização à Luz do Espiritismo",
        "autor": "Emmanuel (psicografia de Francisco Cândido Xavier)",
        "lancamento_original": "1939",
        "psicografia_periodo": "17 de agosto a 21 de setembro de 1938",
        "edicao_feb": "22ª edição (8/1996)",
        "isbn": "85-7328-069-7",
        "traducao": None,
        "editora": "FEB – Federação Espírita Brasileira",
        "pdf": pdf_path.name,
        "pdf_sha256": sha,
        "observacao": (
            "Obra complementar de Nível 2 (M-HIERARQUIA). Páginas citadas são do PDF "
            "da 22ª edição FEB. Prefira sempre o ID canônico (ACL-cXX-sYY-N) como chave estável."
        ),
    }

    (saida_dir / "fonte.json").write_text(json.dumps(fonte_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (saida_dir / "estrutura.json").write_text(
        json.dumps(
            {
                "obra": "ACL",
                "total_paginas_pdf": total_paginas,
                "capitulos": [estrutura_caps[k] for k in caps_presentes],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (saida_dir / "acl.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in registros_itens) + "\n",
        encoding="utf-8",
    )
    (saida_dir / "textos.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in registros_textos) + "\n",
        encoding="utf-8",
    )

    rel_lines = [
        "EspiritAI — Relatório de extração de ACL (A Caminho da Luz)",
        f"PDF: {pdf_path} ({total_paginas} páginas)",
        f"SHA-256: {sha}",
        f"Nível: 2 (obra complementar — Emmanuel / Chico Xavier)",
        f"Capítulos extraídos: {len(caps_presentes)} ({caps_presentes[0]}..{caps_presentes[-1]})",
        f"Unidades principais (itens): {len(registros_itens)}",
        f"Unidades auxiliares (textos): {len(registros_textos)}",
        f"Rodapés extraídos: {len(rodapes)}",
        f"Blocos totais: {total_blocos}",
        f"Anomalias: {len(anomalias)}",
    ]
    if anomalias:
        rel_lines.append("")
        rel_lines.extend(f"  - {a}" for a in anomalias)
    (saida_dir / "relatorio.txt").write_text("\n".join(rel_lines) + "\n", encoding="utf-8")

    return {
        "capitulos": len(caps_presentes),
        "itens": len(registros_itens),
        "textos": len(registros_textos),
        "rodapes": len(rodapes),
        "blocos": total_blocos,
        "anomalias": anomalias,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pdf", type=Path, default=PDF_PADRAO, help="Caminho para acaminhodaluz.pdf")
    ap.add_argument("--saida", type=Path, default=DIR_SAIDA, help="Diretório de saída (padrão: fontes/ACL)")
    args = ap.parse_args()

    if not args.pdf.is_file():
        print(f"ERRO: PDF não encontrado em {args.pdf}", file=sys.stderr)
        return 1

    res = processar(args.pdf, args.saida)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if not res["anomalias"] else 1


if __name__ == "__main__":
    sys.exit(main())
