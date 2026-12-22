#!/usr/bin/env python3
"""Extrai a Revista Espírita (1858–1869, 12 volumes FEB) para a Camada 0 do Crivarium.

Usa ``pdftotext -bbox-layout`` para separar cabeçalhos correntes, numeração de
página, rodapés, cabeçalhos mensais (fascículos), títulos de artigos,
subtítulos/seções, citações/poemas em corpo menor, assinaturas e parágrafos.

Gera em ``fontes/RE-<ANO>/`` (granularidade enxuta por artigo/fascículo):
  * ``fonte.json``       – metadados do volume, tradução e SHA-256 do PDF;
  * ``estrutura.json``   – meses (1–12) e títulos de artigos/seções detectados;
  * ``re_<ano>.jsonl``   – 1 registro JSONL por artigo, blocos ``RE<ANO>-m<MM>-<NNN>-<P>``;
  * ``textos.jsonl``     – textos auxiliares (Apresentação, Notas, Aviso, Nota Explicativa, rodapés);
  * ``itens/RE<ANO>-m<MM>.md`` – 1 arquivo Markdown consolidado por mês (12 por ano);
  * ``textos/*.md``      – textos auxiliares e rodapés em Markdown;
  * ``relatorio.txt``    – páginas, meses, artigos, blocos, tamanho em MB e anomalias.

Uso:
    python3 ferramentas/extrair_re.py [--anos 1858 1859 ...] [--pdf-dir DIR]
"""

from __future__ import annotations

import argparse
import collections
import concurrent.futures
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
DIR_FONTES = RAIZ / "fontes"
ANOS = list(range(1858, 1870))

ROMANOS_ANO = {
    1858: "I", 1859: "II", 1860: "III", 1861: "IV",
    1862: "V", 1863: "VI", 1864: "VII", 1865: "VIII",
    1866: "IX", 1867: "X", 1868: "XI", 1869: "XII",
}

MESES_NUM = {
    "JANEIRO": (1, "Janeiro"),
    "FEVEREIRO": (2, "Fevereiro"),
    "MARÇO": (3, "Março"),
    "MARCO": (3, "Março"),
    "ABRIL": (4, "Abril"),
    "MAIO": (5, "Maio"),
    "JUNHO": (6, "Junho"),
    "JULHO": (7, "Julho"),
    "AGOSTO": (8, "Agosto"),
    "SETEMBRO": (9, "Setembro"),
    "OUTUBRO": (10, "Outubro"),
    "NOVEMBRO": (11, "Novembro"),
    "DEZEMBRO": (12, "Dezembro"),
}

NS = {"x": "http://www.w3.org/1999/xhtml"}
BAD_XML_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
MES_BANNER_RE = re.compile(
    r"\b(JANEIRO|FEVEREIRO|MAR[ÇC]O|ABRIL|MAIO|JUNHO|JULHO|AGOSTO|SETEMBRO|OUTUBRO|NOVEMBRO|DEZEMBRO)\s+DE\s+(\d{4})\b"
)
PALAVRA_RE = re.compile(r"[A-Za-zÀ-ÿ]+")
PALAVRA_HIFEN_FIM_RE = re.compile(r"([A-Za-zÀ-ÿ]+)-$")
PALAVRA_INICIO_RE = re.compile(r"^([A-Za-zÀ-ÿ]+)")

ENCLITICOS = {
    "se", "me", "te", "lhe", "lhes", "nos", "vos",
    "o", "a", "os", "as", "lo", "la", "los", "las", "no", "na", "nas",
}
PREFIXOS_HIFEN = {
    "bem", "mal", "auto", "anti", "ex", "pré", "pós", "pró", "não",
    "semi", "sub", "vice", "recém", "grão", "guarda", "livre", "sócio",
    "supra", "ultra", "extra", "intra", "inter", "contra", "sobre",
    "recíproco", "pseudo", "neo", "proto", "pan", "macro", "micro",
    "franco", "luso", "greco", "anglo", "aero", "eletro", "psico",
}

PROMO_RE = re.compile(
    r"^(O QUE É ESPIRITISMO\?|O que é Espiritismo\?|O LIVRO ESPÍRITA|O livro espírita|"
    r"LITERATURA ESPÍRITA|Literatura espírita|CARIDADE: AMOR EM AÇÃO|"
    r"O EVANGELHO NO LAR|Conselho Editorial:)"
)

TIPOS_ROTULO = {
    "texto": "Texto",
    "citacao": "Citação",
    "assinatura": "Assinatura",
    "nota": "Nota",
}


def localizar_dir_pdfs(pdf_dir_arg: str | None) -> Path:
    """Resolve o diretório dos PDFs da Revista Espírita (inclusive a partir de worktrees)."""
    if pdf_dir_arg:
        return Path(pdf_dir_arg).resolve()
    candidato = RAIZ / "fontes" / "pdf" / "revista-espirita"
    if candidato.exists():
        return candidato
    try:
        common = subprocess.run(
            ["git", "-C", str(RAIZ), "rev-parse", "--git-common-dir"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        if common:
            repo_principal = Path(common).resolve().parent
            alt = repo_principal / "fontes" / "pdf" / "revista-espirita"
            if alt.exists():
                return alt
    except Exception:
        pass
    return candidato


def sha256_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(65536), b""):
            h.update(bloco)
    return h.hexdigest()


def yaml_str(s) -> str:
    return json.dumps(s, ensure_ascii=False)


def limpar_texto(s: str) -> str:
    # Converte soft-hyphen no fim de linha após letra em hífen real para deshifenização; remove os demais
    s = re.sub(r"([A-Za-zÀ-ÿ])\u00ad$", r"\1-", s)
    s = s.replace("\u00ad", "").replace("\u2011", "-").replace("\u037e", ";").replace("\u00a0", " ")
    s = re.sub(r"[ \t]+", " ", s).strip()
    s = re.sub(r"\s+([.,;:!?])", r"\1", s)
    # Normaliza ordinais separados pelo pdftotext ("1 o ," -> "1º,", "2 a parte" -> "2ª parte")
    s = re.sub(r"\b(\d+)\s+o\s*([,.;:)\]])", r"\1º\2", s)
    s = re.sub(r"\b(\d+)\s+o\s+(?=[a-zà-ÿ])", r"\1º ", s)
    s = re.sub(
        r"\b(\d+)\s+a\s+((?:edi[çc]|impress|parte|se[çc]|ordem|classe|p[áa]g|vez|linha|quest))",
        r"\1ª \2",
        s,
        flags=re.I,
    )
    return s


def reconstruir_linha_xml(ln: ET.Element) -> str:
    """Reconstrói texto de `<line>` juntando letras capitulares/versaletes próximas e removendo sobrescritos numéricos."""
    words = ln.findall("x:word", NS)
    if not words:
        return ""
    lh = float(ln.attrib["yMax"]) - float(ln.attrib["yMin"])
    kept: list[ET.Element] = []
    for w in words:
        t = w.text or ""
        wh = float(w.attrib["yMax"]) - float(w.attrib["yMin"])
        if lh > 9.5 and wh < 0.72 * lh and re.fullmatch(r"\d{1,3}", t):
            continue
        kept.append(w)
    if not kept:
        return ""
    parts = [kept[0].text or ""]
    for a, b in zip(kept, kept[1:]):
        gap = float(b.attrib["xMin"]) - float(a.attrib["xMax"])
        bt = b.text or ""
        if -2.0 <= gap <= 0.85:
            parts.append(bt)
        else:
            parts.append(" " + bt)
    return limpar_texto("".join(parts))


@dataclass
class BBoxLine:
    pagina: int
    y1: float
    y2: float
    x1: float
    x2: float
    h: float
    texto: str


def ler_paginas_bbox(pdf: Path, ano: int) -> list[list[BBoxLine]]:
    xml_out = subprocess.run(
        ["pdftotext", "-bbox-layout", str(pdf), "-"],
        check=True, capture_output=True, text=True,
    ).stdout
    root = ET.fromstring(BAD_XML_RE.sub("", xml_out))
    paginas: list[list[BBoxLine]] = []
    y_min_cut = 46.0 if ano == 1858 else 30.0
    y_max_cut = 568.0 if ano == 1858 else 564.0
    for pi, page in enumerate(root.findall(".//x:page", NS), start=1):
        linhas: list[BBoxLine] = []
        for line in page.findall(".//x:line", NS):
            y1 = float(line.attrib["yMin"])
            y2 = float(line.attrib["yMax"])
            x1 = float(line.attrib["xMin"])
            x2 = float(line.attrib["xMax"])
            h = round(y2 - y1, 1)
            if y1 < y_min_cut or y1 >= y_max_cut:
                continue
            txt = reconstruir_linha_xml(line)
            if not txt:
                continue
            linhas.append(BBoxLine(pi, y1, y2, x1, x2, h, txt))
        linhas.sort(key=lambda ln: (round(ln.y1, 1), ln.x1))
        paginas.append(linhas)
    return paginas


def filtrar_sobrescritos_inline(linhas: list[BBoxLine], ano: int) -> list[BBoxLine]:
    """Remove pequenos marcadores sobrescritos soltos no meio do corpo."""
    sup_h = 6.5 if ano == 1858 else 7.2
    rod_min_h = 6.8 if ano == 1858 else 8.0
    rod_max_h = 8.2 if ano == 1858 else 9.6
    body_min_h = 8.8 if ano == 1858 else 10.5

    linhas_normais = [ln for ln in linhas if ln.h >= body_min_h]
    saida: list[BBoxLine] = []
    for ln in linhas:
        if ln.h <= sup_h:
            if any(abs(ln.y1 - other.y1) < 5.0 and rod_min_h <= other.h <= rod_max_h for other in linhas):
                saida.append(ln)
                continue
            if any(ln.y1 >= n.y1 - 4.0 and ln.y1 <= n.y2 + 2.0 for n in linhas_normais):
                continue
            if re.fullmatch(r"\d{1,3}", ln.texto):
                saida.append(ln)
                continue
            continue
        saida.append(ln)
    return saida


def aplicar_capitular(linhas: list[BBoxLine]) -> list[BBoxLine]:
    """Junta capitulares gigantes (h >= 40) à primeira linha do texto adjacente."""
    caps = [ln for ln in linhas if ln.h >= 40.0 and re.fullmatch(r"[A-ZÀ-Ú]", ln.texto)]
    if not caps:
        return linhas
    cap = caps[0]
    rest = [ln for ln in linhas if ln is not cap]
    for ln in rest:
        if abs(ln.y1 - cap.y1) < 25.0 and ln.x1 > cap.x1:
            ln.texto = cap.texto + ln.texto
            break
    return rest


def construir_vocabulario(paginas: list[list[BBoxLine]]) -> tuple[collections.Counter, collections.Counter]:
    simples = collections.Counter()
    hifenadas = collections.Counter()
    for p in paginas:
        for ln in p:
            for w in PALAVRA_RE.findall(ln.texto):
                simples[w.lower()] += 1
            for m in re.finditer(r"\b([A-Za-zÀ-ÿ]+-[A-Za-zÀ-ÿ]+)\b", ln.texto):
                hifenadas[m.group(1).lower()] += 1
    return simples, hifenadas


def juntar_texto(esq: str, dir_: str, simples: collections.Counter, hifenadas: collections.Counter) -> str:
    if not esq:
        return dir_
    if not dir_:
        return esq
    m_esq = PALAVRA_HIFEN_FIM_RE.search(esq)
    if m_esq and dir_.startswith("-") and len(dir_) > 1 and dir_[1].isalpha():
        return esq + dir_[1:]
    m_dir = PALAVRA_INICIO_RE.match(dir_)
    if m_esq and m_dir:
        w1 = m_esq.group(1)
        w2 = m_dir.group(1)
        if w2[0].islower():
            junto = (w1 + w2).lower()
            com_hifen = f"{w1}-{w2}".lower()
            if simples[junto] >= 2 and hifenadas[com_hifen] == 0:
                return esq[:-1] + dir_
            if hifenadas[com_hifen] >= 1 or w2.lower() in ENCLITICOS or w1.lower() in PREFIXOS_HIFEN:
                return esq + dir_
            return esq[:-1] + dir_
        return esq + dir_
    return esq + " " + dir_


@dataclass
class Bloco:
    tipo: str
    texto: str
    paginas: list[int]
    sub: str | None = None

    def juntar(self, ln: BBoxLine, simples: collections.Counter, hifenadas: collections.Counter):
        self.texto = juntar_texto(self.texto, ln.texto, simples, hifenadas)
        if ln.pagina not in self.paginas:
            self.paginas.append(ln.pagina)


@dataclass
class Unidade:
    id: str
    grupo: str
    tipo_item: str
    parte: int | None = None
    parte_titulo: str | None = None
    capitulo: int | None = None
    capitulo_titulo: str | None = None
    secao: str | None = None
    titulo: str | None = None
    blocos: list[Bloco] = field(default_factory=list)

    def paginas(self) -> list[int]:
        return sorted({p for b in self.blocos for p in b.paginas})


def separar_rodapes_pagina(
    linhas: list[BBoxLine],
    ano: int,
    notas_out: list[dict],
    simples: collections.Counter,
    hifenadas: collections.Counter,
) -> list[BBoxLine]:
    """Separa notas de rodapé no pé da página, sem confundir subtítulos ou poemas."""
    rod_h_max = 8.2 if ano == 1858 else 9.6
    sup_h_max = 6.5 if ano == 1858 else 6.0
    fn_x_min = 124.0 if ano == 1858 else 135.0
    fn_y_min = 420.0

    idx_corte = None
    for i, ln in enumerate(linhas):
        if ln.y1 < fn_y_min:
            continue
        eh_rod_cand = (
            (ln.h <= sup_h_max and re.fullmatch(r"\d{1,3}", ln.texto))
            or (ln.h <= rod_h_max and (ln.x1 >= fn_x_min or re.match(r"^(N\.E\.:|Nota\b)", ln.texto)))
        )
        if eh_rod_cand and all(o.h <= rod_h_max and o.x1 >= (fn_x_min - 5.0) for o in linhas[i:]):
            idx_corte = i
            break

    if idx_corte is None:
        return linhas

    corpo = linhas[:idx_corte]
    rod = linhas[idx_corte:]
    atual_num: str | None = None
    atual_txt = ""
    atual_pag = rod[0].pagina
    for ln in rod:
        if ln.h <= sup_h_max and re.fullmatch(r"\d{1,3}", ln.texto):
            if atual_txt:
                notas_out.append({"numero": atual_num, "pagina_pdf": atual_pag, "texto": atual_txt})
            atual_num = ln.texto
            atual_txt = ""
            atual_pag = ln.pagina
            continue
        if re.match(r"^(N\.E\.:|Nota de Allan Kardec:|Nota da Editora:)", ln.texto) and atual_num is None:
            if atual_txt:
                notas_out.append({"numero": None, "pagina_pdf": atual_pag, "texto": atual_txt})
            atual_txt = ln.texto
            atual_pag = ln.pagina
        elif not atual_txt:
            atual_txt = ln.texto
            atual_pag = ln.pagina
        else:
            atual_txt = juntar_texto(atual_txt, ln.texto, simples, hifenadas)
    if atual_txt:
        notas_out.append({"numero": atual_num, "pagina_pdf": atual_pag, "texto": atual_txt})
    return corpo


def eh_assinatura(ln: BBoxLine, ano: int) -> bool:
    h_min, h_max = (9.5, 13.5) if ano == 1858 else (11.0, 15.0)
    if not (h_min <= ln.h <= h_max):
        return False
    if ln.x1 < 175.0 or len(ln.texto) > 60:
        return False
    if ln.texto.endswith((".", "?", "!", ";", ":", ",")):
        return False
    if re.match(r"^[(\d•—–]", ln.texto):
        return False
    pag_w = 425.2 if ano == 1858 else 395.0
    return ln.x2 > pag_w - 85.0 or ln.x1 > 215.0


def extrair_texto_auxiliar(
    paginas: list[list[BBoxLine]],
    p_ini: int,
    p_fim: int,
    uid: str,
    grupo: str,
    titulo: str,
    ano: int,
    notas_out: list[dict],
    simples: collections.Counter,
    hifenadas: collections.Counter,
) -> Unidade:
    u = Unidade(id=uid, grupo=grupo, tipo_item="texto", titulo=titulo, secao=titulo)
    body_x = 56.7 if ano == 1858 else 42.5
    quote_range = (8.8, 9.9) if ano == 1858 else (10.5, 12.2)
    title_cut = 16.0 if ano == 1858 else 20.0

    bloco: Bloco | None = None
    for pi in range(p_ini, p_fim + 1):
        linhas = aplicar_capitular(filtrar_sobrescritos_inline(paginas[pi - 1], ano))
        corpo = separar_rodapes_pagina(linhas, ano, notas_out, simples, hifenadas)
        for ln in corpo:
            if ln.h >= title_cut and re.match(
                r"^(Apresentação da FEB|Notas do tradutor|Aviso|Nota [Ee]xplicativa|Bibliografia consultada)", ln.texto, re.I
            ):
                continue
            eh_cit = quote_range[0] <= ln.h <= quote_range[1] and ln.x1 >= body_x + 12.0
            tipo_b = "citacao" if eh_cit else "texto"
            novo_par = bloco is None or bloco.tipo != tipo_b or (tipo_b == "texto" and ln.x1 >= body_x + 14.0)
            if novo_par:
                bloco = Bloco(tipo_b, ln.texto, [pi])
                u.blocos.append(bloco)
            else:
                bloco.juntar(ln, simples, hifenadas)
    u.blocos = [b for b in u.blocos if b.texto.strip()]
    return u


def detectar_limites_volume(paginas: list[list[BBoxLine]], ano: int) -> tuple[int, int, int, int | None, list[tuple[str, int, int, str]]]:
    """Detecta início de Janeiro, início da Bibliografia (se houver), Nota Explicativa, fim útil e textos frontais."""
    jan_p: int | None = None
    bib_p: int | None = None
    nota_p: int | None = None
    promo_p: int | None = None
    total = len(paginas)

    for pi, linhas in enumerate(paginas, start=1):
        for ln in linhas:
            if jan_p is None and 60.0 <= ln.y1 <= 180.0 and ln.h >= 10.0:
                m = MES_BANNER_RE.search(ln.texto)
                if m and m.group(1) == "JANEIRO" and m.group(2) == str(ano):
                    jan_p = pi
            if pi > total - 25:
                if bib_p is None and re.match(r"^Bibliografia\s+consultada$", ln.texto, re.I) and ln.h >= 15.0:
                    bib_p = pi
                if nota_p is None and re.match(r"^Nota\s+[Ee]xplicativa", ln.texto) and ln.h >= 15.0:
                    nota_p = pi
                if promo_p is None and PROMO_RE.match(ln.texto):
                    promo_p = pi

    if jan_p is None:
        raise RuntimeError(f"RE_{ano}: não foi possível detectar a página inicial de JANEIRO DE {ano}")

    if nota_p is None:
        nota_p = promo_p or (total + 1)

    fim_nota_p = (promo_p - 1) if promo_p else total
    # Remove páginas totalmente vazias ao final (ex.: p. 543-544 em RE_1858)
    while fim_nota_p >= nota_p and not paginas[fim_nota_p - 1]:
        fim_nota_p -= 1

    # Detecta textos auxiliares frontais (Apresentação, Notas do tradutor, Aviso) antes de Janeiro
    front_defs: list[tuple[str, int, int, str]] = []
    markers: list[tuple[int, str, str]] = []
    for pi in range(1, jan_p):
        for ln in paginas[pi - 1]:
            if ln.h >= 20.0 and re.match(r"^Apresenta[çc][ãa]o da FEB$", ln.texto, re.I):
                markers.append((pi, "apresentacao_feb", "Apresentação da FEB"))
            elif ln.h >= 20.0 and re.match(r"^Notas? do tradutor$", ln.texto, re.I):
                markers.append((pi, "notas_tradutor", "Notas do tradutor"))
            elif ln.h >= 20.0 and re.match(r"^Aviso$", ln.texto, re.I):
                markers.append((pi, "aviso", "Aviso"))

    for i, (p_ini, slug, tit) in enumerate(markers):
        p_fim = (markers[i + 1][0] - 1) if (i + 1 < len(markers)) else (jan_p - 1)
        while p_fim >= p_ini and not paginas[p_fim - 1]:
            p_fim -= 1
        if p_fim >= p_ini:
            front_defs.append((slug, p_ini, p_fim, tit))

    return jan_p, bib_p, nota_p, fim_nota_p, front_defs


def extrair_volume(ano: int, pdf_dir: Path, catalogo_meta: dict[str, dict]) -> dict:
    codigo = f"RE-{ano}"
    prefixo_id = f"RE{ano}"
    pdf = pdf_dir / f"RE_{ano}.pdf"
    if not pdf.exists():
        raise FileNotFoundError(f"PDF não encontrado: {pdf}")

    sha = sha256_arquivo(pdf)
    cat = catalogo_meta.get(codigo, {})
    if cat.get("sha256") and cat["sha256"] != sha:
        raise RuntimeError(f"{codigo}: SHA-256 divergente do catalogo.json ({sha} != {cat['sha256']})")

    paginas = ler_paginas_bbox(pdf, ano)
    simples, hifenadas = construir_vocabulario(paginas)
    jan_p, bib_p, nota_p, fim_nota_p, front_defs = detectar_limites_volume(paginas, ano)
    corpo_fim_p = bib_p if (bib_p is not None and bib_p < nota_p) else nota_p

    notas: list[dict] = []
    anomalias: list[str] = []
    textos_aux: list[Unidade] = []

    for slug, p1, p2, tit in front_defs:
        u = extrair_texto_auxiliar(paginas, p1, p2, f"{prefixo_id}-{slug}", slug, tit, ano, notas, simples, hifenadas)
        if u.blocos:
            textos_aux.append(u)

    # Corpo principal (Janeiro .. Dezembro)
    body_x = 56.7 if ano == 1858 else 42.5
    quote_range = (8.8, 9.9) if ano == 1858 else (10.5, 12.2)

    unidades: list[Unidade] = []
    estrutura_meses: list[dict] = []
    mes_dict: dict | None = None
    mes_num: int | None = None
    mes_nome = ""
    mes_codigo = ""
    art_idx = 0
    atual: Unidade | None = None
    bloco: Bloco | None = None
    ultimo_heading: str | None = None  # "title" | "subtitle" | None

    def abrir_mes(num: int, nome: str, pag: int):
        nonlocal mes_dict, mes_num, mes_nome, mes_codigo, art_idx, atual, bloco, ultimo_heading
        mes_num = num
        mes_nome = nome
        mes_codigo = f"m{num:02d}"
        art_idx = 0
        atual = None
        bloco = None
        ultimo_heading = None
        mes_dict = {
            "numero": num,
            "codigo": mes_codigo,
            "nome": nome,
            "pagina_pdf": pag,
            "artigos": [],
        }
        estrutura_meses.append(mes_dict)

    def abrir_artigo(tit: str, pag: int) -> Unidade:
        nonlocal art_idx, atual, bloco
        if mes_num is None:
            raise RuntimeError(f"{codigo} p.{pag}: artigo antes do cabeçalho do mês: {tit!r}")
        art_idx += 1
        uid = f"{prefixo_id}-{mes_codigo}-{art_idx:03d}"
        u = Unidade(
            id=uid,
            grupo=mes_codigo,
            tipo_item="artigo",
            parte=mes_num,
            parte_titulo=f"{mes_nome} de {ano}",
            capitulo=art_idx,
            capitulo_titulo=tit,
            secao=tit,
            titulo=tit,
        )
        unidades.append(u)
        if mes_dict is not None:
            mes_dict["artigos"].append({
                "id": uid,
                "ordem": art_idx,
                "titulo": tit,
                "pagina_pdf": pag,
                "secoes": [],
            })
        atual = u
        bloco = None
        return u

    for pi in range(jan_p, corpo_fim_p):
        linhas = filtrar_sobrescritos_inline(paginas[pi - 1], ano)
        corpo = separar_rodapes_pagina(linhas, ano, notas, simples, hifenadas)

        # Detecta banner mensal (capa do fascículo)
        banner_y_max = 0.0
        for ln in corpo:
            if 60.0 <= ln.y1 <= 180.0 and ln.h >= 10.0:
                m = MES_BANNER_RE.search(ln.texto)
                if m and m.group(2) == str(ano):
                    mnum, mnome = MESES_NUM[m.group(1)]
                    abrir_mes(mnum, mnome, pi)
                    banner_y_max = max(banner_y_max, ln.y2 + 12.0)
                    break

        for ln in corpo:
            # Ignora elementos do cabeçalho do fascículo (Revista Espírita / Jornal / ANO X ... Nº M)
            if banner_y_max and ln.y1 < banner_y_max:
                continue

            # 1) Título principal de artigo
            if ano == 1858:
                eh_titulo = 15.5 <= ln.h <= 25.0
                eh_subtitulo = (
                    (12.0 <= ln.h <= 14.5 and not re.match(r"^(?:\d+\s*o\b|–|Resp\.|N\s*ota\b)", ln.texto) and not eh_assinatura(ln, ano))
                    or (ln.h == 8.0 and ln.x1 >= 80.0 and ln.texto.isupper() and len(ln.texto) <= 65)
                )
            else:
                eh_titulo = 20.5 <= ln.h <= 26.0
                eh_subtitulo = 16.0 <= ln.h < 20.5

            # Caso especial (ex.: RE-1861 Dezembro 'Aviso'): fascículo inicia com subtítulo h=17 antes de qualquer artigo h=22.7
            if not eh_titulo and eh_subtitulo and atual is None:
                eh_titulo = True
                eh_subtitulo = False

            # Caso especial (ex.: RE-1860 Jun–Out 'Aviso' h=13.4, RE-1864 Dez 'AVISO – ...' h=11.2)
            if atual is None and not eh_titulo and re.match(r"^Aviso(?:\s*[–—-]|$)", ln.texto, re.I):
                abrir_artigo("Aviso", pi)
                ultimo_heading = None
                resto = re.sub(r"^Aviso\s*[–—-]?\s*", "", ln.texto, flags=re.I).strip()
                if resto:
                    bloco = Bloco("texto", resto, [pi])
                    atual.blocos.append(bloco)
                continue

            if eh_titulo:
                if ultimo_heading == "title" and atual is not None:
                    novo_tit = juntar_texto(atual.titulo or "", ln.texto, simples, hifenadas)
                    atual.titulo = novo_tit
                    atual.capitulo_titulo = novo_tit
                    atual.secao = novo_tit
                    if mes_dict and mes_dict["artigos"]:
                        mes_dict["artigos"][-1]["titulo"] = novo_tit
                else:
                    abrir_artigo(ln.texto, pi)
                    ultimo_heading = "title"
                continue

            if eh_subtitulo and atual is not None:
                if ultimo_heading == "subtitle" and bloco is not None and bloco.sub == "subtitulo":
                    bloco.juntar(ln, simples, hifenadas)
                    if mes_dict and mes_dict["artigos"] and mes_dict["artigos"][-1]["secoes"]:
                        mes_dict["artigos"][-1]["secoes"][-1] = bloco.texto
                else:
                    bloco = Bloco("texto", ln.texto, [pi], sub="subtitulo")
                    atual.blocos.append(bloco)
                    if mes_dict and mes_dict["artigos"]:
                        mes_dict["artigos"][-1]["secoes"].append(ln.texto)
                    ultimo_heading = "subtitle"
                continue

            # Subtítulo secundário em corpo menor logo após o título principal (ex.: "(Segundo artigo)")
            if (
                ultimo_heading in ("title", "subtitle")
                and atual is not None
                and quote_range[0] <= ln.h <= quote_range[1]
                and ln.x1 >= body_x + 12.0
                and not ln.texto.endswith((".", "!", "?"))
                and not ln.texto.startswith("(")
                and len(ln.texto) <= 95
            ):
                bloco = Bloco("texto", ln.texto, [pi], sub="subtitulo")
                atual.blocos.append(bloco)
                if mes_dict and mes_dict["artigos"]:
                    mes_dict["artigos"][-1]["secoes"].append(ln.texto)
                ultimo_heading = "subtitle"
                continue

            ultimo_heading = None

            if atual is None:
                abrir_artigo("Abertura", pi)
                anomalias.append(f"p.{pi}: texto anterior a título explícito em {mes_nome}; criada unidade 'Abertura'")

            # 2) Assinatura alinhada à direita
            if eh_assinatura(ln, ano) and bloco is not None and bloco.tipo in ("texto", "citacao"):
                atual.blocos.append(Bloco("assinatura", ln.texto, [pi]))
                bloco = None
                continue

            # 3) Parágrafos de corpo e citações/versos em corpo menor
            eh_cit = quote_range[0] <= ln.h <= quote_range[1] and ln.x1 >= body_x + 12.0
            tipo_b = "citacao" if eh_cit else "texto"
            novo_par = (
                bloco is None
                or bloco.sub == "subtitulo"
                or bloco.tipo != tipo_b
                or (tipo_b == "texto" and ln.x1 >= body_x + 14.0)
                or (tipo_b == "citacao" and ano == 1858 and ln.x1 >= body_x + 40.0)
            )
            if novo_par:
                bloco = Bloco(tipo_b, ln.texto, [pi])
                atual.blocos.append(bloco)
            else:
                bloco.juntar(ln, simples, hifenadas)

    # Bibliografia consultada (quando presente antes da Nota Explicativa, ex.: RE-1858 p.531–536)
    if bib_p is not None and bib_p < nota_p:
        u_bib = extrair_texto_auxiliar(
            paginas, bib_p, nota_p - 1,
            f"{prefixo_id}-bibliografia", "bibliografia", "Bibliografia consultada (FEB)",
            ano, notas, simples, hifenadas,
        )
        if u_bib.blocos:
            textos_aux.append(u_bib)

    # Nota Explicativa (final do volume)
    if nota_p <= fim_nota_p and nota_p <= len(paginas):
        u_ne = extrair_texto_auxiliar(
            paginas, nota_p, fim_nota_p,
            f"{prefixo_id}-nota_explicativa", "nota_explicativa", "Nota Explicativa (FEB)",
            ano, notas, simples, hifenadas,
        )
        if u_ne.blocos:
            textos_aux.append(u_ne)

    # Sanitiza unidades sem blocos (caso exista título órfão)
    unidades_validas: list[Unidade] = []
    for u in unidades:
        u.blocos = [b for b in u.blocos if b.texto.strip()]
        if u.blocos:
            unidades_validas.append(u)
        else:
            anomalias.append(f"{u.id}: unidade sem blocos descartada ({u.titulo!r})")
    unidades = unidades_validas

    # Auditorias de integridade e unicidade
    if len(estrutura_meses) != 12:
        anomalias.append(f"Esperados 12 meses, detectados {len(estrutura_meses)}")

    uids = [u.id for u in unidades] + [u.id for u in textos_aux]
    if len(uids) != len(set(uids)):
        anomalias.append("IDs de unidade duplicados detectados")

    # Escrever arquivos em fontes/RE-<ANO>/
    saida = DIR_FONTES / codigo
    for sub in ("itens", "textos"):
        shutil.rmtree(saida / sub, ignore_errors=True)
    (saida / "itens").mkdir(parents=True, exist_ok=True)
    (saida / "textos").mkdir(parents=True, exist_ok=True)

    rom = ROMANOS_ANO[ano]
    fonte_meta = {
        "obra": codigo,
        "nivel": 1,
        "titulo": cat.get("titulo") or f"Revista Espírita — Ano {rom} ({ano})",
        "titulo_original": f"Revue Spirite — Journal d'Études Psychologiques (Année {rom}, {ano})",
        "autor": "Allan Kardec (dir.)",
        "lancamento_original": str(ano),
        "edicao_base_original": f"Coleção original francesa de {ano} (Paris)",
        "editora": "FEB – Federação Espírita Brasileira",
        "traducao": "Evandro Noleto Bezerra",
        "pdf": f"RE_{ano}.pdf",
        "pdf_sha256": sha,
        "paginas_pdf_total": len(paginas),
        "observacao": (
            "Páginas citadas são as do PDF oficial da FEB. Prefira sempre o ID canônico "
            "da unidade e do bloco (RE<ANO>-m<MM>-<NNN>-<P>) como chave estável entre edições."
        ),
    }
    (saida / "fonte.json").write_text(json.dumps(fonte_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (saida / "estrutura.json").write_text(
        json.dumps({"obra": codigo, "ano": ano, "meses": estrutura_meses}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    jsonl_nome = f"re_{ano}.jsonl"
    bids_vistos: set[str] = set()
    por_mes: dict[str, list[Unidade]] = collections.defaultdict(list)
    with (saida / jsonl_nome).open("w", encoding="utf-8") as jl:
        for u in unidades:
            blocos_json = []
            for i, b in enumerate(u.blocos, start=1):
                bid = f"{u.id}-{i}"
                if bid in bids_vistos:
                    raise RuntimeError(f"bloco_id duplicado: {bid}")
                bids_vistos.add(bid)
                blocos_json.append({
                    "id": bid,
                    "tipo": b.tipo,
                    "sub": b.sub,
                    "texto": b.texto,
                    "paginas_pdf": b.paginas,
                })
            reg = {
                "id": u.id,
                "obra": codigo,
                "grupo": u.grupo,
                "questao": None,
                "tipo_item": u.tipo_item,
                "parte": u.parte,
                "parte_titulo": u.parte_titulo,
                "capitulo": u.capitulo,
                "capitulo_titulo": u.capitulo_titulo,
                "secao": u.secao,
                "titulo": u.titulo,
                "paginas_pdf": u.paginas(),
                "traducao": "Evandro Noleto Bezerra",
                "blocos": blocos_json,
            }
            jl.write(json.dumps(reg, ensure_ascii=False) + "\n")
            por_mes[u.grupo].append(u)

    # 1 arquivo Markdown consolidado por mês (12 arquivos por ano em itens/)
    for m_info in estrutura_meses:
        m_cod = m_info["codigo"]
        m_nome = m_info["nome"]
        unids_mes = por_mes.get(m_cod, [])
        pags_mes = sorted({p for u in unids_mes for p in u.paginas()})
        md_lines = [
            "---",
            f"id: {prefixo_id}-{m_cod}",
            f"obra: {codigo}",
            f"mes: {m_info['numero']}",
            f"mes_nome: {yaml_str(m_nome)}",
            f"artigos: {len(unids_mes)}",
            f"paginas_pdf: {pags_mes}",
            'traducao: "Evandro Noleto Bezerra (FEB)"',
            "---",
            "",
            f"# {codigo} — {m_nome} de {ano}",
            "",
        ]
        for u in unids_mes:
            md_lines += [f"## {u.id} — {u.titulo}", ""]
            for b in u.blocos:
                if b.sub == "subtitulo":
                    md_lines += [f"### {b.texto}", ""]
                elif b.tipo == "assinatura":
                    md_lines += [f"— *{b.texto}*", ""]
                else:
                    md_lines += [b.texto, ""]
        (saida / "itens" / f"{prefixo_id}-{m_cod}.md").write_text("\n".join(md_lines), encoding="utf-8")

    # Textos auxiliares + rodapés
    with (saida / "textos.jsonl").open("w", encoding="utf-8") as tjl:
        for u in textos_aux:
            blocos_json = []
            for i, b in enumerate(u.blocos, start=1):
                bid = f"{u.id}-{i}"
                if bid in bids_vistos:
                    raise RuntimeError(f"bloco_id duplicado: {bid}")
                bids_vistos.add(bid)
                blocos_json.append({
                    "id": bid,
                    "tipo": b.tipo,
                    "sub": b.sub,
                    "texto": b.texto,
                    "paginas_pdf": b.paginas,
                })
            tjl.write(json.dumps({
                "id": u.id,
                "obra": codigo,
                "grupo": u.grupo,
                "titulo": u.titulo or u.id,
                "parte": None,
                "capitulo": None,
                "paginas_pdf": u.paginas(),
                "traducao": "Evandro Noleto Bezerra",
                "blocos": blocos_json,
            }, ensure_ascii=False) + "\n")
            nome_md = u.id.split("-", 1)[1]
            linhas_md = [
                "---", f"id: {u.id}", f"obra: {codigo}",
                f"titulo: {yaml_str(u.titulo or u.id)}",
                f"paginas_pdf: {u.paginas()}", "---", "",
                f"# {u.titulo or u.id}", "",
            ]
            for b in u.blocos:
                linhas_md += [b.texto, ""]
            (saida / "textos" / f"{nome_md}.md").write_text("\n".join(linhas_md), encoding="utf-8")

        rod_md = ["---", f"id: {prefixo_id}-rodapes", f"obra: {codigo}", 'titulo: "Notas de rodapé"', "---", "", "# Notas de rodapé", ""]
        for idx, n in enumerate(notas, start=1):
            num = n["numero"] or str(idx)
            rid = f"{prefixo_id}-rodape-{idx}"
            bid = f"{rid}-1"
            if bid in bids_vistos:
                raise RuntimeError(f"bloco_id duplicado: {bid}")
            bids_vistos.add(bid)
            tjl.write(json.dumps({
                "id": rid,
                "obra": codigo,
                "grupo": "rodapes",
                "titulo": f"Nota de rodapé {num}",
                "item": num,
                "paginas_pdf": [n["pagina_pdf"]],
                "traducao": "Evandro Noleto Bezerra",
                "blocos": [{"id": bid, "tipo": "nota", "texto": n["texto"], "paginas_pdf": [n["pagina_pdf"]]}],
            }, ensure_ascii=False) + "\n")
            rod_md += [f"## Nota {num} (p. {n['pagina_pdf']} do PDF)", "", n["texto"], ""]
        if notas:
            (saida / "textos" / "rodapes.md").write_text("\n".join(rod_md), encoding="utf-8")

    # Estatísticas e relatório
    por_tipo = collections.Counter(b.tipo for u in unidades for b in u.blocos)
    total_blocos = sum(len(u.blocos) for u in unidades) + sum(len(u.blocos) for u in textos_aux) + len(notas)
    total_bytes = sum(p.stat().st_size for p in saida.rglob("*") if p.is_file())
    total_mb = total_bytes / (1024 * 1024)

    rel = [
        f"Obra: {codigo} — {fonte_meta['titulo']}",
        f"PDF: RE_{ano}.pdf ({len(paginas)} páginas)  sha256={sha}",
        f"Tradução: {fonte_meta['traducao']} ({fonte_meta['editora']})",
        f"Meses detectados: {len(estrutura_meses)}",
        f"Artigos/unidades principais ({jsonl_nome}): {len(unidades)}",
        f"Textos auxiliares: {len(textos_aux)} + {len(notas)} notas de rodapé",
        f"Total de blocos literais: {total_blocos}",
        f"Blocos por tipo (unidades principais): {dict(por_tipo)}",
        f"Tamanho gerado em disco: {total_mb:.2f} MB",
    ]
    if anomalias:
        rel += ["Anomalias:"] + [f"  {a}" for a in anomalias]
    else:
        rel += ["Anomalias: nenhuma"]
    (saida / "relatorio.txt").write_text("\n".join(rel) + "\n", encoding="utf-8")

    return {
        "obra": codigo,
        "paginas": len(paginas),
        "meses": len(estrutura_meses),
        "unidades": len(unidades),
        "aux": len(textos_aux),
        "notas": len(notas),
        "blocos": total_blocos,
        "mb": total_mb,
        "anomalias": anomalias,
    }


def carregar_catalogo() -> dict[str, dict]:
    cat_path = DIR_FONTES / "catalogo.json"
    if not cat_path.exists():
        return {}
    dados = json.loads(cat_path.read_text(encoding="utf-8"))
    return {o["codigo"]: o for o in dados.get("obras", []) if o.get("codigo")}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--anos", nargs="+", type=int, default=ANOS, choices=ANOS, help="Anos a extrair (padrão: 1858–1869)")
    ap.add_argument("--pdf-dir", default=None, help="Diretório contendo RE_1858.pdf .. RE_1869.pdf")
    ap.add_argument("--workers", type=int, default=4, help="Número de processos paralelos (padrão: 4)")
    args = ap.parse_args()

    pdf_dir = localizar_dir_pdfs(args.pdf_dir)
    if not pdf_dir.exists():
        print(f"ERRO: diretório de PDFs não encontrado: {pdf_dir}", file=sys.stderr)
        return 1

    catalogo = carregar_catalogo()
    anos = sorted(dict.fromkeys(args.anos))
    resultados: list[dict] = []

    workers = max(1, min(args.workers, len(anos)))
    if workers == 1:
        for ano in anos:
            resultados.append(extrair_volume(ano, pdf_dir, catalogo))
    else:
        with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as pool:
            futs = {pool.submit(extrair_volume, ano, pdf_dir, catalogo): ano for ano in anos}
            for fut in concurrent.futures.as_completed(futs):
                resultados.append(fut.result())

    resultados.sort(key=lambda r: r["obra"])
    algum_erro = False
    tot_pags = tot_unid = tot_blocos = 0
    tot_mb = 0.0
    for r in resultados:
        tot_pags += r["paginas"]
        tot_unid += r["unidades"]
        tot_blocos += r["blocos"]
        tot_mb += r["mb"]
        print(
            f"[{r['obra']}] pags={r['paginas']:3d} | meses={r['meses']:2d} | "
            f"unidades={r['unidades']:3d} | aux={r['aux']:1d} | rodapes={r['notas']:3d} | "
            f"blocos={r['blocos']:5d} | {r['mb']:.2f} MB | anomalias={len(r['anomalias'])}"
        )
        for a in r["anomalias"]:
            print(f"  ANOMALIA: {a}")
            algum_erro = True

    print(f"TOTAL ({len(resultados)} volumes): pags={tot_pags} | unidades={tot_unid} | blocos={tot_blocos} | {tot_mb:.2f} MB")
    return 1 if algum_erro else 0


if __name__ == "__main__":
    sys.exit(main())
