#!/usr/bin/env python3
"""Extrai LM, ESE, CI e AG (PDFs oficiais FEB) para a Camada 0 do EspiritAI.

Usa ``pdftotext -bbox-layout`` para separar com precisão cabeçalhos, numeração
de página, rodapés, títulos de parte/capítulo/seção, citações em corpo menor
(ex.: versículos do Evangelho em ESE), assinaturas de Espíritos e parágrafos.

Gera em ``fontes/<OBRA>/`` no mesmo contrato de ``fontes/LE/``:
  * ``fonte.json``       – metadados da obra, edição FEB, tradução e SHA-256;
  * ``estrutura.json``   – partes e capítulos extraídos;
  * ``<obra>.jsonl``     – unidades numeradas principais (para o compilador);
  * ``textos.jsonl``     – textos auxiliares (introdução, prefácio, notas, rodapés...);
  * ``itens/<ID>.md``    – uma unidade por arquivo Markdown com frontmatter YAML;
  * ``textos/*.md``      – textos auxiliares em Markdown;
  * ``relatorio.txt``    – estatísticas, sequência de itens e eventuais anomalias.

Uso:
    python3 ferramentas/extrair_pentateuco.py [--obras LM ESE CI AG]
"""

from __future__ import annotations

import argparse
import collections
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
DIR_PDF_KARDEC = RAIZ / "fontes" / "pdf" / "kardec"
DIR_FONTES = RAIZ / "fontes"

NS = {"x": "http://www.w3.org/1999/xhtml"}
BAD_XML_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
ROMANOS = {"I": 1, "V": 5, "X": 10, "L": 50}
CAP_RE = re.compile(r"^CAP[ÍI]TULO\s+([IVXL]+)$")
ITEM_RE = re.compile(r"^(\d{1,3})\.\s+(.*)$")
ROMANO_ITEM_RE = re.compile(r"^[IVXL]+$")
PALAVRA_RE = re.compile(r"[A-Za-zÀ-ÿ]+")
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
PALAVRA_HIFEN_FIM_RE = re.compile(r"([A-Za-zÀ-ÿ]+)-$")
PALAVRA_INICIO_RE = re.compile(r"^([A-Za-zÀ-ÿ]+)")

TIPOS_ROTULO = {
    "texto": "Texto",
    "citacao": "Citação",
    "mensagem": "Instrução dos Espíritos",
    "pergunta": "Pergunta",
    "resposta": "Resposta",
    "assinatura": "Assinatura",
    "nota": "Nota",
}

CONFIG_OBRAS = {
    "LM": {
        "pdf": "LM_O_Livro_dos_Mediuns.pdf",
        "titulo": "O Livro dos Médiuns",
        "titulo_original": "Le Livre des médiums ou Guide des médiums et des évocateurs",
        "lancamento_original": "1861-01-15",
        "edicao_base_original": "Edição histórica francesa (1861 e revisões de Kardec)",
        "edicao_feb": "81ª edição – 14ª impressão (Edição Histórica, 4/2026)",
        "isbn": "978-85-7328-729-5",
        "traducao": "Guillon Ribeiro",
        "editora": "FEB – Federação Espírita Brasileira",
        "body_h_min": 13.0,
        "quote_h_range": (11.8, 12.9),
        "section_h_min": 15.8,
        "heading_max_h": 27.0,
        "mirrored": False,
        "body_x_odd": 49.6,
        "body_x_even": 49.6,
        "pag_nota_editora": (9, 10),
        "pag_prefacio": None,
        "pag_intro": (11, 14),
        "pag_corpo_ini": 15,
        "pag_nota_expl": 413,
        "pag_indice_fim": 419,
        "partes_paginas": {15: (1, "Noções preliminares"), 61: (2, "Das manifestações espíritas")},
        "modo_itens": "continuo",
    },
    "ESE": {
        "pdf": "ESE_O_Evangelho_Segundo_o_Espiritismo.pdf",
        "titulo": "O Evangelho segundo o Espiritismo",
        "titulo_original": "L'Évangile selon le spiritisme",
        "lancamento_original": "1864-04",
        "edicao_base_original": "3ª edição francesa (1865), revista e modificada por Allan Kardec",
        "edicao_feb": "131ª edição – 19ª impressão (4/2026)",
        "isbn": "978-85-7328-730-1",
        "traducao": "Guillon Ribeiro",
        "editora": "FEB – Federação Espírita Brasileira",
        "body_h_min": 14.5,
        "quote_h_range": (12.0, 13.3),
        "section_h_min": 16.0,
        "heading_max_h": 27.0,
        "mirrored": True,
        "body_x_odd": 42.5,
        "body_x_even": 56.7,
        "pag_nota_editora": (11, 14),
        "pag_prefacio": (15, 16),
        "pag_intro": (17, 40),
        "pag_corpo_ini": 41,
        "pag_nota_expl": 371,
        "pag_indice_fim": 377,
        "partes_paginas": {41: (1, "Capítulos I–XXVIII")},
        "modo_itens": "por_capitulo",
    },
    "CI": {
        "pdf": "CI_O_Ceu_e_o_Inferno.pdf",
        "titulo": "O Céu e o Inferno",
        "titulo_original": "Le Ciel et l'Enfer ou la Justice divine selon le spiritisme",
        "lancamento_original": "1865-08-01",
        "edicao_base_original": "Edição histórica francesa (1865 e revisões de Kardec)",
        "edicao_feb": "61ª edição – 15ª impressão (Edição Histórica, 4/2026)",
        "isbn": "978-85-7328-731-8",
        "traducao": "Manuel Justiniano Quintão",
        "editora": "FEB – Federação Espírita Brasileira",
        "body_h_min": 14.5,
        "quote_h_range": (12.0, 13.3),
        "section_h_min": 16.0,
        "heading_max_h": 27.0,
        "mirrored": False,
        "body_x_odd": 49.6,
        "body_x_even": 49.6,
        "pag_nota_editora": None,
        "pag_prefacio": None,
        "pag_intro": None,
        "pag_corpo_ini": 9,
        "pag_nota_expl": 379,
        "pag_indice_fim": 385,
        "partes_paginas": {9: (1, "Doutrina"), 149: (2, "Exemplos")},
        "modo_itens": "ci",
    },
    "AG": {
        "pdf": "AG_A_Genese.pdf",
        "titulo": "A Gênese",
        "titulo_original": "La Genèse, les miracles et les prédictions selon le spiritisme",
        "lancamento_original": "1868-01-06",
        "edicao_base_original": (
            "Edição Histórica FEB (trad. Guillon Ribeiro). Nota: existe debate editorial "
            "entre a 1ª–4ª edições francesas (1868) e a 5ª edição francesa (1872, póstuma), "
            "a conferir em eventual revisão com o original francês."
        ),
        "edicao_feb": "53ª edição – 15ª impressão (Edição Histórica, 4/2026)",
        "isbn": "978-85-7328-732-5",
        "traducao": "Guillon Ribeiro",
        "editora": "FEB – Federação Espírita Brasileira",
        "body_h_min": 14.5,
        "quote_h_range": (12.0, 13.3),
        "section_h_min": 16.0,
        "heading_max_h": 27.0,
        "mirrored": False,
        "body_x_odd": 49.6,
        "body_x_even": 49.6,
        "pag_nota_editora": (9, 9),
        "pag_prefacio": None,
        "pag_intro": (10, 12),
        "pag_corpo_ini": 13,
        "pag_nota_expl": 358,
        "pag_indice_fim": 363,
        "partes_paginas": {
            13: (1, "A Gênese segundo o Espiritismo"),
            218: (2, "Os milagres segundo o Espiritismo"),
            301: (3, "As predições segundo o Espiritismo"),
        },
        "modo_itens": "por_capitulo",
    },
}


def romano(s: str) -> int:
    total, anterior = 0, 0
    for ch in reversed(s):
        v = ROMANOS[ch]
        total += -v if v < anterior else v
        anterior = max(anterior, v)
    return total


def limpar_texto(s: str) -> str:
    s = s.replace("\u00ad", "").replace("\u2011", "-").replace("\u037e", ";").replace("\u00a0", " ")
    s = re.sub(r"[ \t]+", " ", s).strip()
    # Normaliza ordinais separados por pdftotext ("1 o ," -> "1º,", "3 a edição" -> "3ª edição")
    s = re.sub(r"\b(\d+)\s+o\s*([,.;:)\]])", r"\1º\2", s)
    s = re.sub(r"\b(\d+)\s+o\s+(?=[a-zà-ÿ])", r"\1º ", s)
    s = re.sub(r"\b(\d+)\s+a\s+((?:edi[çc]|impress|parte|se[çc]|ordem|classe|p[áa]g|vez|linha|quest))", r"\1ª \2", s, flags=re.I)
    return s


def sha256_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(65536), b""):
            h.update(bloco)
    return h.hexdigest()


def yaml_str(s) -> str:
    return json.dumps(s, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Leitura via pdftotext -bbox-layout
# ---------------------------------------------------------------------------

@dataclass
class BBoxLine:
    pagina: int
    y1: float
    y2: float
    x1: float
    x2: float
    h: float
    texto: str


def ler_paginas_bbox(pdf: Path) -> list[list[BBoxLine]]:
    xml_out = subprocess.run(
        ["pdftotext", "-bbox-layout", str(pdf), "-"],
        check=True, capture_output=True, text=True,
    ).stdout
    root = ET.fromstring(BAD_XML_RE.sub("", xml_out))
    paginas: list[list[BBoxLine]] = []
    for pi, page in enumerate(root.findall(".//x:page", NS), start=1):
        linhas: list[BBoxLine] = []
        for line in page.findall(".//x:line", NS):
            y1 = float(line.attrib["yMin"])
            y2 = float(line.attrib["yMax"])
            x1 = float(line.attrib["xMin"])
            x2 = float(line.attrib["xMax"])
            h = round(y2 - y1, 1)
            # Descarta cabeçalho corrente e número de página
            if y1 < 38.0 or y1 > 605.0:
                continue
            words = [w.text for w in line.findall("x:word", NS) if w.text]
            txt = limpar_texto(" ".join(words))
            if not txt:
                continue
            # Descarta ornamento tipográfico "M" entre título e capítulo
            if h >= 30.0 and txt == "M":
                continue
            linhas.append(BBoxLine(pi, y1, y2, x1, x2, h, txt))
        # Ordena por y (tolerando pequenas variações em linhas paralelas) e x
        linhas.sort(key=lambda ln: (round(ln.y1, 1), ln.x1))
        paginas.append(linhas)
    return paginas


def filtrar_sobrescritos_inline(linhas: list[BBoxLine]) -> list[BBoxLine]:
    """Remove pequenos fragmentos sobrescritos isolados ('o', 'a', dígitos) no meio do corpo."""
    linhas_normais = [ln for ln in linhas if ln.h >= 11.5]
    saida: list[BBoxLine] = []
    for ln in linhas:
        if ln.h <= 8.5:
            # Se coincide verticalmente com linha de rodapé (<11pt), preserva (é número de nota)
            if any(abs(ln.y1 - other.y1) < 5.0 and 9.0 <= other.h <= 11.2 for other in linhas):
                saida.append(ln)
                continue
            # Caso contrário, se é marcador solto no meio do corpo ('o', 'a', dígito), descarta
            if any(ln.y1 >= n.y1 - 4.0 and ln.y1 <= n.y2 + 2.0 for n in linhas_normais):
                continue
            # Ainda pode ser número de nota solto acima de texto de rodapé
            if re.fullmatch(r"\d{1,3}", ln.texto):
                saida.append(ln)
                continue
            continue
        saida.append(ln)
    return saida


# ---------------------------------------------------------------------------
# Deshifenização inteligente baseada na frequência lexical da própria obra
# ---------------------------------------------------------------------------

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
    m_dir = PALAVRA_INICIO_RE.match(dir_)
    if m_esq and m_dir:
        w1 = m_esq.group(1)
        w2 = m_dir.group(1)
        # Se a segunda parte começa com minúscula, decide se mantém o hífen
        if w2[0].islower():
            junto = (w1 + w2).lower()
            com_hifen = f"{w1}-{w2}".lower()
            if simples[junto] >= 2 and hifenadas[com_hifen] == 0:
                return esq[:-1] + dir_
            if hifenadas[com_hifen] >= 1 or w2.lower() in ENCLITICOS or w1.lower() in PREFIXOS_HIFEN:
                return esq + dir_
            if simples[junto] >= 1:
                return esq[:-1] + dir_
            # Padrão português de quebra silábica no InDesign: junta sem hífen
            return esq[:-1] + dir_
        return esq + dir_
    return esq + " " + dir_


# ---------------------------------------------------------------------------
# Unidades e blocos
# ---------------------------------------------------------------------------

@dataclass
class Bloco:
    tipo: str
    texto: str
    paginas: list[int]
    sub: str | None = None

    def juntar(self, ln: BBoxLine, simples, hifenadas):
        self.texto = juntar_texto(self.texto, ln.texto, simples, hifenadas)
        if ln.pagina not in self.paginas:
            self.paginas.append(ln.pagina)


@dataclass
class Unidade:
    id: str
    grupo: str            # itens | nota_editora | prefacio | introducao | nota_explicativa | cap30 | cap31 | cap32 | ...
    tipo_item: str        # item | exemplo | texto | dissertacao | vocabulario | regulamento
    parte: int | None = None
    parte_titulo: str | None = None
    capitulo: int | None = None
    capitulo_titulo: str | None = None
    secao: str | None = None
    item: int | None = None
    titulo: str | None = None
    blocos: list[Bloco] = field(default_factory=list)

    def paginas(self) -> list[int]:
        return sorted({p for b in self.blocos for p in b.paginas})


# ---------------------------------------------------------------------------
# Extração de rodapés e corpo por página
# ---------------------------------------------------------------------------

def separar_rodapes_pagina(linhas: list[BBoxLine], notas_out: list[dict], simples, hifenadas) -> list[BBoxLine]:
    corpo: list[BBoxLine] = []
    # Encontra início de rodapé: primeira linha pequena (h <= 10.6) seguida só por linhas pequenas/números
    idx_corte = None
    for i, ln in enumerate(linhas):
        if ln.h <= 10.6:
            # Verifica se todas as linhas abaixo são rodapé (h <= 10.8)
            if all(o.h <= 10.8 for o in linhas[i:]):
                idx_corte = i
                break
    if idx_corte is None:
        return linhas

    corpo = linhas[:idx_corte]
    rod = linhas[idx_corte:]
    # Separa cada nota pelo número sobrescrito (h <= 8.5) ou início "N.E.:" / "Nota de Allan Kardec:"
    atual_num: str | None = None
    atual_txt = ""
    atual_pag = rod[0].pagina
    i = 0
    while i < len(rod):
        ln = rod[i]
        if ln.h <= 8.5 and re.fullmatch(r"\d{1,3}", ln.texto):
            if atual_txt:
                notas_out.append({"numero": atual_num, "pagina_pdf": atual_pag, "texto": atual_txt})
            atual_num = ln.texto
            atual_txt = ""
            atual_pag = ln.pagina
            i += 1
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
        i += 1
    if atual_txt:
        notas_out.append({"numero": atual_num, "pagina_pdf": atual_pag, "texto": atual_txt})
    return corpo


def extrair_texto_corrido(paginas, p_ini, p_fim, uid, titulo, cfg, notas_out, simples, hifenadas) -> Unidade:
    u = Unidade(id=uid, grupo=uid.split("-", 1)[1], tipo_item="texto", titulo=titulo)
    bloco: Bloco | None = None
    for pi in range(p_ini, p_fim + 1):
        linhas = filtrar_sobrescritos_inline(paginas[pi - 1])
        corpo = separar_rodapes_pagina(linhas, notas_out, simples, hifenadas)
        body_x = cfg["body_x_odd"] if (cfg["mirrored"] and pi % 2 == 1) else cfg["body_x_even"]
        for ln in corpo:
            # Ignora o próprio título da seção no topo
            if ln.h >= 17.5 and re.match(r"^(NOTA DA EDITORA|PREF[ÁA]CIO|INTRODU[ÇC][ÃA]O|NOTA EXPLICATIVA)", ln.texto, re.I):
                continue
            # Cabeçalho de item romano (I, II, III, IV...) ou subtítulo
            if ln.h >= 16.0 or (ROMANO_ITEM_RE.match(ln.texto) and ln.x1 > body_x + 80):
                u.blocos.append(Bloco("texto", ln.texto, [pi], sub="subtitulo"))
                bloco = None
                continue
            eh_cit = cfg["quote_h_range"][0] <= ln.h <= cfg["quote_h_range"][1] and ln.x1 >= body_x + 15
            tipo_b = "citacao" if eh_cit else "texto"
            novo_par = (
                bloco is None
                or bloco.tipo != tipo_b
                or (tipo_b == "texto" and ln.x1 >= body_x + 15)
            )
            if novo_par:
                bloco = Bloco(tipo_b, ln.texto, [pi])
                u.blocos.append(bloco)
            else:
                bloco.juntar(ln, simples, hifenadas)
    return u


# ---------------------------------------------------------------------------
# Extração do corpo principal por obra
# ---------------------------------------------------------------------------

def eh_assinatura(ln: BBoxLine, body_x: float, pag_w: float = 439.4) -> bool:
    # Linhas curtas alinhadas à direita (ex.: "Santo Agostinho", "São Luís", "O Espírito de Verdade")
    if ln.h < 12.0 or ln.h > 16.0:
        return False
    if ln.x1 < 185 or len(ln.texto) > 55:
        return False
    if ln.texto.endswith((".", "?", "!", ";", ":", ",")):
        return False
    if re.match(r"^[(\d•—–]", ln.texto):
        return False
    # Confere que está realmente empurrada para a direita
    return ln.x2 > pag_w - 85 or ln.x1 > 240


def extrair_obra(codigo: str) -> tuple[dict, list[str]]:
    cfg = CONFIG_OBRAS[codigo]
    pdf = DIR_PDF_KARDEC / cfg["pdf"]
    if not pdf.exists():
        raise FileNotFoundError(f"PDF não encontrado: {pdf}")

    paginas = ler_paginas_bbox(pdf)
    simples, hifenadas = construir_vocabulario(paginas)
    notas: list[dict] = []
    anomalias: list[str] = []

    textos_aux: list[Unidade] = []
    if cfg["pag_nota_editora"]:
        p1, p2 = cfg["pag_nota_editora"]
        textos_aux.append(extrair_texto_corrido(paginas, p1, p2, f"{codigo}-nota_editora", "Nota da Editora", cfg, notas, simples, hifenadas))
    if cfg["pag_prefacio"]:
        p1, p2 = cfg["pag_prefacio"]
        textos_aux.append(extrair_texto_corrido(paginas, p1, p2, f"{codigo}-prefacio", "Prefácio", cfg, notas, simples, hifenadas))
    if cfg["pag_intro"]:
        p1, p2 = cfg["pag_intro"]
        textos_aux.append(extrair_texto_corrido(paginas, p1, p2, f"{codigo}-introducao", "Introdução", cfg, notas, simples, hifenadas))

    unidades: list[Unidade] = []
    estrutura_partes: list[dict] = []
    parte_atual_dict: dict | None = None
    cap_atual_dict: dict | None = None

    parte_num = 1
    parte_titulo = cfg["partes_paginas"].get(cfg["pag_corpo_ini"], (1, ""))[1]
    cap_num: int | None = None
    cap_titulo = ""
    secao = ""
    em_instrucoes = False
    em_cap_titulo = False
    em_resumo_cap = False
    modo_exemplos_ci = False
    exemplo_idx = 0
    lm_especial: str | None = None  # cap30 | cap31 | cap32

    atual: Unidade | None = None
    bloco: Bloco | None = None
    ultima_item = 0

    def registrar_parte(num: int, tit: str):
        nonlocal parte_atual_dict, parte_num, parte_titulo
        parte_num, parte_titulo = num, tit
        parte_atual_dict = {"numero": num, "titulo": tit, "capitulos": []}
        estrutura_partes.append(parte_atual_dict)

    def registrar_capitulo(num: int, tit: str, pag: int):
        nonlocal cap_atual_dict, cap_num, cap_titulo
        cap_num, cap_titulo = num, tit
        if parte_atual_dict is None:
            registrar_parte(parte_num, parte_titulo)
        cap_atual_dict = {"numero": num, "titulo": tit, "pagina_pdf": pag, "secoes": []}
        parte_atual_dict["capitulos"].append(cap_atual_dict)

    def registrar_secao(tit: str):
        nonlocal secao
        secao = tit
        if cap_atual_dict is not None and tit not in cap_atual_dict["secoes"]:
            cap_atual_dict["secoes"].append(tit)

    def nova_unidade(uid: str, tipo_item: str, item: int | None = None, titulo: str | None = None, grupo: str = "itens") -> Unidade:
        nonlocal atual, bloco
        u = Unidade(
            id=uid, grupo=grupo, tipo_item=tipo_item,
            parte=parte_num, parte_titulo=parte_titulo,
            capitulo=cap_num, capitulo_titulo=cap_titulo,
            secao=secao or None, item=item, titulo=titulo,
        )
        if grupo == "itens":
            unidades.append(u)
        else:
            textos_aux.append(u)
        atual = u
        bloco = None
        return u

    for pi in range(cfg["pag_corpo_ini"], cfg["pag_nota_expl"]):
        if pi in cfg["partes_paginas"]:
            pnum, ptit = cfg["partes_paginas"][pi]
            registrar_parte(pnum, ptit)
            if codigo == "CI" and pnum == 2:
                modo_exemplos_ci = True
            # Páginas divisórias de parte (ex.: LM p.15/61, CI p.9/149, AG p.13/218/301) não têm itens
            if codigo != "ESE":
                atual, bloco = None, None
                cap_num = None
                continue

        linhas = filtrar_sobrescritos_inline(paginas[pi - 1])
        corpo = separar_rodapes_pagina(linhas, notas, simples, hifenadas)
        body_x = cfg["body_x_odd"] if (cfg["mirrored"] and pi % 2 == 1) else cfg["body_x_even"]

        for ln in corpo:
            # 1) Novo capítulo (subcapítulos do Regulamento em LM Cap. XXX têm h >= 16 e travessão)
            m_cap = CAP_RE.match(ln.texto)
            if m_cap and ln.y1 < 220 and ln.x1 > 120 and ln.h <= 15.0:
                cnum = romano(m_cap.group(1))
                registrar_capitulo(cnum, "", pi)
                em_cap_titulo = True
                em_resumo_cap = False
                em_instrucoes = False
                secao = ""
                exemplo_idx = 0
                if cfg["modo_itens"] != "continuo":
                    ultima_item = 0
                atual, bloco = None, None
                if codigo == "LM" and cnum in (30, 31, 32):
                    lm_especial = f"cap{cnum}"
                else:
                    lm_especial = None
                continue

            # 2) Título de capítulo (linhas com h >= 28 logo após CAPÍTULO)
            if em_cap_titulo and ln.h >= 28.0:
                cap_titulo = (cap_titulo + " " + ln.texto).strip()
                if cap_atual_dict is not None:
                    cap_atual_dict["titulo"] = cap_titulo
                continue
            if em_cap_titulo and ln.h < 28.0:
                em_cap_titulo = False
                em_resumo_cap = True

            # 3) Resumo com marcadores ("• ... • ...") logo abaixo do título do capítulo
            if em_resumo_cap:
                if (
                    "•" in ln.texto
                    or (
                        bloco is None
                        and ln.h < cfg["section_h_min"]
                        and not ITEM_RE.match(ln.texto)
                        and ln.x1 > body_x + 4
                        and len(ln.texto) < 110
                    )
                ):
                    if not re.match(r"^\d+\.", ln.texto) and not (ln.h >= cfg["section_h_min"]):
                        continue
                em_resumo_cap = False

            # 4) Capítulos especiais de LM (XXX Regulamento, XXXI Dissertações, XXXII Vocabulário)
            if codigo == "LM" and lm_especial is not None:
                if atual is None:
                    tipo_esp = {"cap30": "regulamento", "cap31": "dissertacao", "cap32": "vocabulario"}[lm_especial]
                    nova_unidade(f"LM-{lm_especial}", tipo_esp, titulo=cap_titulo, grupo=lm_especial)
                if ln.h >= cfg["section_h_min"] or ROMANO_ITEM_RE.match(ln.texto):
                    atual.blocos.append(Bloco("texto", ln.texto, [pi], sub="subtitulo"))
                    bloco = None
                    continue
                if eh_assinatura(ln, body_x):
                    atual.blocos.append(Bloco("assinatura", ln.texto, [pi]))
                    bloco = None
                    continue
                if bloco is None or ln.x1 >= body_x + 15:
                    bloco = Bloco("texto", ln.texto, [pi])
                    atual.blocos.append(bloco)
                else:
                    bloco.juntar(ln, simples, hifenadas)
                continue

            # 5) Cabeçalhos de seção / subtítulo (ou novo exemplo em CI Parte 2!)
            if cfg["section_h_min"] <= ln.h <= cfg["heading_max_h"]:
                # Se a linha anterior também foi cabeçalho de seção na mesma página (título em 2 linhas), concatena
                if re.match(r"^Instru[çc][õo]es dos Esp[íi]ritos$", ln.texto, re.I):
                    em_instrucoes = True
                    registrar_secao(ln.texto)
                    bloco = None
                    continue
                if modo_exemplos_ci and cap_num is not None and cap_num >= 2 and ln.h >= 19.0:
                    exemplo_idx += 1
                    registrar_secao(ln.texto)
                    nova_unidade(
                        f"CI-p2c{cap_num:02d}-e{exemplo_idx:02d}",
                        "exemplo", item=exemplo_idx, titulo=ln.texto,
                    )
                    continue
                if modo_exemplos_ci and cap_num == 1 and ln.h >= 19.0:
                    registrar_secao(ln.texto)
                    bloco = None
                    continue
                if bloco is not None and bloco.tipo == "subtitulo" and pi == bloco.paginas[-1]:
                    bloco.texto += " " + ln.texto
                    registrar_secao(bloco.texto)
                    continue
                registrar_secao(ln.texto)
                bloco = None
                continue

            # 6) Em CI Parte 2 (Cap. II–VIII), perguntas/respostas dentro do exemplo atual
            if modo_exemplos_ci and cap_num is not None and cap_num >= 2:
                if atual is None:
                    exemplo_idx += 1
                    nova_unidade(f"CI-p2c{cap_num:02d}-e{exemplo_idx:02d}", "exemplo", item=exemplo_idx, titulo=secao or cap_titulo)
                if ln.x1 >= body_x + 15 and re.match(r"^\d+\.\s+", ln.texto):
                    bloco = Bloco("pergunta", ln.texto, [pi])
                    atual.blocos.append(bloco)
                    continue
                if ln.x1 >= body_x + 15 and re.match(r"^—\s*R\.", ln.texto):
                    bloco = Bloco("resposta", ln.texto, [pi])
                    atual.blocos.append(bloco)
                    continue
                if eh_assinatura(ln, body_x):
                    atual.blocos.append(Bloco("assinatura", ln.texto, [pi]))
                    bloco = None
                    continue
                eh_cit = cfg["quote_h_range"][0] <= ln.h <= cfg["quote_h_range"][1] and ln.x1 >= body_x + 15
                tipo_b = "citacao" if eh_cit else "texto"
                if bloco is None or bloco.tipo != tipo_b or (tipo_b == "texto" and ln.x1 >= body_x + 15):
                    if bloco is not None and bloco.tipo in ("pergunta", "resposta") and ln.x1 < body_x + 15 and tipo_b == "texto":
                        bloco.juntar(ln, simples, hifenadas)
                        continue
                    bloco = Bloco(tipo_b, ln.texto, [pi])
                    atual.blocos.append(bloco)
                else:
                    bloco.juntar(ln, simples, hifenadas)
                continue

            # 7) Detecção de início de item numerado (LM, ESE, CI Parte 1, CI P2C1, AG)
            m_it = ITEM_RE.match(ln.texto)
            n_cand = int(m_it.group(1)) if m_it else -1
            eh_altura_item = (
                ln.h >= cfg["body_h_min"]
                or codigo == "ESE"
                or (
                    codigo == "AG"
                    and (
                        bool(re.match(r"^\d+\.\s+CAP[ÍI]TULO\s+\d+", ln.texto))
                        or (n_cand == 1 and ultima_item == 0)
                    )
                )
            )
            if m_it and ln.x1 >= body_x + 15 and ln.h >= 12.0 and eh_altura_item:
                n = int(m_it.group(1))
                # Em ESE alguns capítulos têm versículos citados em fonte 12.7 numerados (1. Não penseis...)
                eh_sequencia = (
                    (n == ultima_item + 1)
                    or (cfg["modo_itens"] != "continuo" and n == 1 and ultima_item == 0)
                    or (cfg["modo_itens"] != "continuo" and n > ultima_item and n <= ultima_item + 4)
                )
                if eh_sequencia and cap_num is not None:
                    if n != ultima_item + 1 and cfg["modo_itens"] == "continuo":
                        anomalias.append(f"p.{pi}: salto de item em {codigo} ({ultima_item} -> {n})")
                    ultima_item = n
                    if codigo == "LM":
                        uid = f"LM-i{n:04d}"
                    elif codigo == "ESE":
                        uid = f"ESE-c{cap_num:02d}-i{n:04d}"
                    elif codigo == "CI":
                        uid = f"CI-p{parte_num}c{cap_num:02d}-i{n:04d}"
                    else:  # AG
                        uid = f"AG-c{cap_num:02d}-i{n:04d}"
                    nova_unidade(uid, "item", item=n)
                    eh_cit = cfg["quote_h_range"][0] <= ln.h <= cfg["quote_h_range"][1]
                    tipo_b = "citacao" if eh_cit else ("mensagem" if em_instrucoes else "texto")
                    bloco = Bloco(tipo_b, ln.texto, [pi])
                    atual.blocos.append(bloco)
                    continue

            # 8) Continuação do item atual (ou preâmbulo do capítulo antes do item 1)
            if atual is None:
                if cap_num is None:
                    continue
                if codigo == "CI":
                    uid_pre = f"CI-p{parte_num}c{cap_num:02d}-intro"
                else:
                    uid_pre = f"{codigo}-c{cap_num:02d}-intro"
                nova_unidade(uid_pre, "texto", titulo=cap_titulo, grupo="preambulos")

            if eh_assinatura(ln, body_x) and (em_instrucoes or (bloco is not None and bloco.tipo in ("texto", "mensagem", "citacao"))):
                atual.blocos.append(Bloco("assinatura", ln.texto, [pi]))
                bloco = None
                continue

            eh_cit = cfg["quote_h_range"][0] <= ln.h <= cfg["quote_h_range"][1] and ln.x1 >= body_x + 15
            tipo_b = "citacao" if eh_cit else ("mensagem" if em_instrucoes else "texto")
            novo_par = (
                bloco is None
                or bloco.tipo != tipo_b
                or (tipo_b != "citacao" and ln.x1 >= body_x + 15)
            )
            if novo_par:
                bloco = Bloco(tipo_b, ln.texto, [pi])
                atual.blocos.append(bloco)
            else:
                bloco.juntar(ln, simples, hifenadas)

    # Nota Explicativa (antes do Índice Geral)
    if cfg["pag_nota_expl"] and cfg["pag_indice_fim"] > cfg["pag_nota_expl"]:
        textos_aux.append(
            extrair_texto_corrido(
                paginas, cfg["pag_nota_expl"], cfg["pag_indice_fim"] - 1,
                f"{codigo}-nota_explicativa", "Nota Explicativa (FEB)", cfg, notas, simples, hifenadas,
            )
        )

    # Escrever arquivos em fontes/<OBRA>/
    saida = DIR_FONTES / codigo
    for sub in ("itens", "textos"):
        shutil.rmtree(saida / sub, ignore_errors=True)
    (saida / "itens").mkdir(parents=True, exist_ok=True)
    (saida / "textos").mkdir(parents=True, exist_ok=True)

    sha = sha256_arquivo(pdf)
    fonte_meta = {
        "obra": codigo,
        "nivel": 1,
        "titulo": cfg["titulo"],
        "titulo_original": cfg["titulo_original"],
        "autor": "Allan Kardec",
        "lancamento_original": cfg["lancamento_original"],
        "edicao_base_original": cfg["edicao_base_original"],
        "edicao_feb": cfg["edicao_feb"],
        "isbn": cfg["isbn"],
        "traducao": cfg["traducao"],
        "editora": cfg["editora"],
        "pdf": cfg["pdf"],
        "pdf_sha256": sha,
        "observacao": (
            "Páginas citadas são as do PDF oficial da FEB. Prefira sempre o ID canônico "
            "do item e do bloco como chave estável entre edições."
        ),
    }
    (saida / "fonte.json").write_text(json.dumps(fonte_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (saida / "estrutura.json").write_text(
        json.dumps({"obra": codigo, "partes": estrutura_partes}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    jsonl_nome = f"{codigo.lower()}.jsonl"
    with (saida / jsonl_nome).open("w", encoding="utf-8") as jl:
        for u in unidades:
            reg = {
                "id": u.id,
                "obra": codigo,
                "grupo": u.grupo,
                "questao": u.item if u.tipo_item == "item" else None,
                "tipo_item": u.tipo_item,
                "parte": u.parte,
                "parte_titulo": u.parte_titulo,
                "capitulo": u.capitulo,
                "capitulo_titulo": u.capitulo_titulo,
                "secao": u.secao,
                "titulo": u.titulo,
                "paginas_pdf": u.paginas(),
                "traducao": cfg["traducao"],
                "blocos": [
                    {"id": f"{u.id}-{i}", "tipo": b.tipo, "sub": b.sub, "texto": b.texto, "paginas_pdf": b.paginas}
                    for i, b in enumerate(u.blocos, 1)
                ],
            }
            jl.write(json.dumps(reg, ensure_ascii=False) + "\n")

            fm = [
                "---",
                f"id: {u.id}",
                f"obra: {codigo}",
                f"tipo_item: {u.tipo_item}",
                f"parte: {u.parte}",
                f"parte_titulo: {yaml_str(u.parte_titulo)}",
                f"capitulo: {u.capitulo}",
                f"capitulo_titulo: {yaml_str(u.capitulo_titulo)}",
                f"secao: {yaml_str(u.secao)}",
                f"item: {u.item if u.item is not None else 'null'}",
                f"paginas_pdf: {u.paginas()}",
                f"traducao: {yaml_str(cfg['traducao'] + ' (FEB)')}",
                "---",
                "",
                f"# {u.id}" + (f" — {u.titulo}" if u.titulo else f" — Cap. {u.capitulo}" + (f", item {u.item}" if u.item else "")),
                "",
            ]
            linhas_md = []
            ant = None
            for b in u.blocos:
                if b.tipo == "assinatura":
                    linhas_md += [f"— *{b.texto}*", ""]
                    ant = None
                    continue
                rot = TIPOS_ROTULO.get(b.tipo, b.tipo.title())
                if b.tipo != ant or b.tipo in ("pergunta", "resposta"):
                    linhas_md += [f"### {rot}", ""]
                linhas_md += [b.texto, ""]
                ant = b.tipo
            (saida / "itens" / f"{u.id}.md").write_text("\n".join(fm + linhas_md), encoding="utf-8")

    # Textos auxiliares + rodapés
    with (saida / "textos.jsonl").open("w", encoding="utf-8") as tjl:
        for u in textos_aux:
            tjl.write(json.dumps({
                "id": u.id,
                "obra": codigo,
                "grupo": u.grupo,
                "titulo": u.titulo or u.id,
                "parte": u.parte,
                "capitulo": u.capitulo,
                "paginas_pdf": u.paginas(),
                "traducao": cfg["traducao"],
                "blocos": [
                    {"id": f"{u.id}-{i}", "tipo": b.tipo, "sub": b.sub, "texto": b.texto, "paginas_pdf": b.paginas}
                    for i, b in enumerate(u.blocos, 1)
                ],
            }, ensure_ascii=False) + "\n")
            nome_md = u.id.split("-", 1)[1]
            linhas_md = [
                "---", f"id: {u.id}", f"obra: {codigo}",
                f"titulo: {yaml_str(u.titulo or u.id)}",
                f"paginas_pdf: {u.paginas()}", "---", "",
                f"# {u.titulo or u.id}", "",
            ]
            for b in u.blocos:
                if b.sub == "subtitulo":
                    linhas_md += [f"## {b.texto}", ""]
                elif b.tipo == "assinatura":
                    linhas_md += [f"— *{b.texto}*", ""]
                else:
                    linhas_md += [b.texto, ""]
            (saida / "textos" / f"{nome_md}.md").write_text("\n".join(linhas_md), encoding="utf-8")

        rod_md = ["---", f"id: {codigo}-rodapes", f"obra: {codigo}", 'titulo: "Notas de rodapé"', "---", "", "# Notas de rodapé", ""]
        for idx, n in enumerate(notas, start=1):
            num = n["numero"] or str(idx)
            rid = f"{codigo}-rodape-{idx}"
            tjl.write(json.dumps({
                "id": rid, "obra": codigo, "grupo": "rodapes",
                "titulo": f"Nota de rodapé {num}", "item": num,
                "paginas_pdf": [n["pagina_pdf"]], "traducao": cfg["traducao"],
                "blocos": [{"id": f"{rid}-1", "tipo": "nota", "texto": n["texto"], "paginas_pdf": [n["pagina_pdf"]]}],
            }, ensure_ascii=False) + "\n")
            rod_md += [f"## Nota {num} (p. {n['pagina_pdf']} do PDF)", "", n["texto"], ""]
        if notas:
            (saida / "textos" / "rodapes.md").write_text("\n".join(rod_md), encoding="utf-8")

    # Relatório e verificações de sequência
    por_tipo = collections.Counter(b.tipo for u in unidades for b in u.blocos)
    total_blocos = sum(len(u.blocos) for u in unidades) + sum(len(u.blocos) for u in textos_aux) + len(notas)
    if codigo == "LM":
        nums = sorted(u.item for u in unidades if u.item is not None)
        faltam = sorted(set(range(1, 351)) - set(nums))
        if faltam:
            anomalias.append(f"LM itens faltando (1..350): {faltam}")

    rel = [
        f"Obra: {codigo} — {cfg['titulo']}",
        f"PDF: {cfg['pdf']}  sha256={sha}",
        f"Tradução: {cfg['traducao']} ({cfg['edicao_feb']})",
        f"Partes: {len(estrutura_partes)} | Capítulos: {sum(len(p['capitulos']) for p in estrutura_partes)}",
        f"Unidades principais ({jsonl_nome}): {len(unidades)}",
        f"Textos auxiliares: {len(textos_aux)} + {len(notas)} notas de rodapé",
        f"Total de blocos literais: {total_blocos}",
        f"Blocos por tipo (unidades principais): {dict(por_tipo)}",
    ]
    if anomalias:
        rel += ["Anomalias:"] + [f"  {a}" for a in anomalias]
    else:
        rel += ["Anomalias: nenhuma"]
    (saida / "relatorio.txt").write_text("\n".join(rel) + "\n", encoding="utf-8")
    return {"obra": codigo, "unidades": len(unidades), "aux": len(textos_aux), "notas": len(notas), "blocos": total_blocos, "anomalias": len(anomalias)}, anomalias


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--obras", nargs="+", default=["LM", "ESE", "CI", "AG"], choices=list(CONFIG_OBRAS))
    args = ap.parse_args()

    algum_erro = False
    for cod in args.obras:
        info, anoms = extrair_obra(cod)
        print(
            f"[{cod:3s}] unidades={info['unidades']:4d} | aux={info['aux']:2d} | "
            f"rodapes={info['notas']:3d} | blocos={info['blocos']:5d} | anomalias={info['anomalias']}"
        )
        for a in anoms:
            print(f"      ANOMALIA: {a}")
            algum_erro = True
    return 1 if algum_erro else 0


if __name__ == "__main__":
    sys.exit(main())
