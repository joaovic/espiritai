#!/usr/bin/env python3
"""Extrai OP (Obras Póstumas) e QEE (O que é o Espiritismo) para a Camada 0 do EspiritAI.

Usa ``pdftotext -bbox-layout`` para separar cabeçalhos correntes, numeração de
página, rodapés, títulos de parte/capítulo/seção, citações/observações em corpo
menor (11,2 pt), diálogos (Crítico/Cético/Padre vs. Allan Kardec em QEE; P./R.
em OP), assinaturas e parágrafos.

Gera em ``fontes/<OBRA>/`` no mesmo contrato de ``fontes/LM/``:
  * ``fonte.json``       – metadados da obra, edição FEB, tradução e SHA-256;
  * ``estrutura.json``   – partes, capítulos e seções extraídos;
  * ``<obra>.jsonl``     – unidades principais (para o compilador);
  * ``textos.jsonl``     – textos auxiliares (biografia, preâmbulo, notas, rodapés...);
  * ``itens/<ID>.md``    – uma unidade por arquivo Markdown com frontmatter YAML;
  * ``textos/*.md``      – textos auxiliares em Markdown;
  * ``relatorio.txt``    – estatísticas, sequência de itens e eventuais anomalias.

Uso:
    python3 ferramentas/extrair_apoio.py [--obras OP QEE] [--pdf-dir DIR]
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
DIR_FONTES = RAIZ / "fontes"

NS = {"x": "http://www.w3.org/1999/xhtml"}
BAD_XML_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
ITEM_RE = re.compile(r"^(\d{1,3})\.\s+(.*)$")
ROMANO_ITEM_RE = re.compile(r"^[IVXL]+$")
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

QEE_INTERLOCUTOR_RE = re.compile(r"^(Visitante|V\.|Um abade\.|Padre\.|Um livre-pensador\.)\s+[—–]\s+(.*)$")
QEE_KARDEC_RE = re.compile(r"^(Allan Kardec|A\.\s*K\.)\s+[—–]\s+(.*)$")
OP_PERGUNTA_RE = re.compile(r"^(?:P\.|Questão|Pergunta(?:\s*\([^)]*\))?)\s+[—–]\s+(.*)$")
OP_RESPOSTA_RE = re.compile(r"^(?:R\.|Resposta)\s+[—–]\s+(.*)$")
NOTA_INLINE_RE = re.compile(r"^(?:Nota(?:\s*\([^)]+\))?|Observação)\s+[—–-]", re.I)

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
    "OP": {
        "pdf": "OP_Obras_Postumas.pdf",
        "titulo": "Obras Póstumas",
        "titulo_original": "Œuvres posthumes",
        "lancamento_original": "1890",
        "edicao_base_original": "1ª edição francesa (Paris, 1890), organizada por P.-G. Leymarie",
        "edicao_feb": "41ª edição – 1ª impressão (7/2019)",
        "isbn": "978-85-7328-767-7",
        "traducao": "Guillon Ribeiro",
        "editora": "FEB – Federação Espírita Brasileira",
        "body_x": 42.5,
        "quote_h_range": (10.9, 11.6),
        "auxiliares_iniciais": [
            ("OP-nota_editora", "nota_editora", "Nota da Editora", 10, 10),
            ("OP-biografia", "biografia", "Biografia de Allan Kardec", 12, 18),
            ("OP-discurso", "discurso", "Discurso pronunciado junto ao túmulo de Allan Kardec", 20, 29),
        ],
        "pag_corpo_ini": 30,
        "pag_corpo_fim": 331,
        "auxiliares_finais": [
            ("OP-apendice", "apendice", "Apêndice", 332, 335),
            ("OP-nota_explicativa", "nota_explicativa", "Nota Explicativa (FEB)", 336, 340),
        ],
    },
    "QEE": {
        "pdf": "QEE_O_que_e_o_Espiritismo.pdf",
        "titulo": "O que é o Espiritismo",
        "titulo_original": "Qu’est-ce que le spiritisme",
        "lancamento_original": "1859-06",
        "edicao_base_original": "Edição francesa (Paris, 1859) e revisões posteriores",
        "edicao_feb": "56ª edição – 7ª impressão (11/2019)",
        "isbn": "978-85-7328-766-0",
        "traducao": "Redação de Reformador (1884)",
        "editora": "FEB – Federação Espírita Brasileira",
        "body_x": 42.5,
        "quote_h_range": (10.9, 11.6),
        "auxiliares_iniciais": [
            ("QEE-biografia", "biografia", "Biografia de Allan Kardec (por Henri Sausse)", 8, 39),
            ("QEE-preambulo", "preambulo", "Preâmbulo", 40, 41),
        ],
        "pag_corpo_ini": 42,
        "pag_corpo_fim": 177,
        "auxiliares_finais": [
            ("QEE-posfacio", "posfacio", "Posfácio", 178, 183),
            ("QEE-nota_explicativa", "nota_explicativa", "Nota Explicativa (FEB)", 184, 188),
        ],
    },
}


def localizar_dir_pdf(pdf_dir_arg: Path | None = None) -> Path:
    """Resolve o diretório de PDFs (suporta execução no repo principal ou em worktree)."""
    if pdf_dir_arg is not None:
        return pdf_dir_arg
    candidato = RAIZ / "fontes" / "pdf" / "kardec"
    if candidato.exists():
        return candidato
    git_entry = RAIZ / ".git"
    if git_entry.is_file():
        conteudo = git_entry.read_text(encoding="utf-8").strip()
        if conteudo.startswith("gitdir:"):
            gdir = Path(conteudo.split(":", 1)[1].strip())
            # .../repo/.git/worktrees/<nome> -> .../repo
            for parent in gdir.parents:
                if parent.name == ".git":
                    alt = parent.parent / "fontes" / "pdf" / "kardec"
                    if alt.exists():
                        return alt
    return candidato


def limpar_texto(s: str) -> str:
    s = s.replace("\u00ad", "").replace("\u2011", "-").replace("\u037e", ";").replace("\u00a0", " ")
    s = re.sub(r"[ \t]+", " ", s).strip()
    s = re.sub(r"\bDr\s+\.", "Dr.", s)
    # Normaliza ordinais separados por pdftotext ("1 o ," -> "1º,", "3 a edição" -> "3ª edição")
    s = re.sub(r"\b(\d+)\s+o\s*([,.;:)\]])", r"\1º\2", s)
    s = re.sub(r"\b(\d+)\s+o\s+(?=[a-zà-ÿ])", r"\1º ", s)
    s = re.sub(
        r"\b(\d+)\s+a\s+((?:edi[çc]|impress|parte|se[çc]|ordem|classe|p[áa]g|vez|linha|quest|feira))",
        r"\1ª \2",
        s,
        flags=re.I,
    )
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
# Leitura via pdftotext -bbox-layout (com fusão de versaletes e limpeza de sobrescritos)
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


def _montar_texto_linha(words_el: list[ET.Element]) -> str:
    """Reconstrói texto da linha fundindo versaletes e removendo números sobrescritos de nota."""
    tokens: list[tuple[str, float, float, float]] = []
    for w in words_el:
        txt = w.text or ""
        if not txt:
            continue
        wh = round(float(w.attrib["yMax"]) - float(w.attrib["yMin"]), 1)
        wx1 = float(w.attrib["xMin"])
        wx2 = float(w.attrib["xMax"])
        tokens.append((txt, wh, wx1, wx2))
    if not tokens:
        return ""

    max_h = max(t[1] for t in tokens)
    filtrados: list[tuple[str, float, float, float]] = []
    merge_next = False
    for idx, (txt, wh, wx1, wx2) in enumerate(tokens):
        # Hífen mole isolado entre letras ("r" + "\xad" + "ecusa" -> "recusa")
        if txt == "\u00ad":
            if filtrados:
                merge_next = True
            continue
        if merge_next and filtrados:
            prev_t, prev_h, prev_x1, _ = filtrados[-1]
            filtrados[-1] = (prev_t + txt, prev_h, prev_x1, wx2)
            merge_next = False
            continue
        merge_next = False

        # Remove número sobrescrito de rodapé embutido no título/corpo (ex.: "Teoria da beleza 12")
        if max_h >= 10.5 and txt.isdigit() and wh <= 0.65 * max_h:
            if idx > 0 and filtrados and filtrados[-1][0] in ("m", "cm", "km"):
                prev_t, prev_h, prev_x1, _ = filtrados[-1]
                if txt == "2":
                    filtrados[-1] = (prev_t + "²", prev_h, prev_x1, wx2)
                    continue
                if txt == "3":
                    filtrados[-1] = (prev_t + "³", prev_h, prev_x1, wx2)
                    continue
            continue
        # Funde versaletes separadas por pdftotext ("N ota" -> "Nota", "A llan" -> "Allan")
        if (
            filtrados
            and filtrados[-1][1] >= 9.0
            and wh <= 0.82 * filtrados[-1][1]
            and len(filtrados[-1][0]) == 1
            and filtrados[-1][0].isupper()
            and txt[0].islower()
            and txt not in ("o", "a", "os", "as")
            and (wx1 - filtrados[-1][3]) <= 1.0
        ):
            prev_t, prev_h, prev_x1, _ = filtrados[-1]
            filtrados[-1] = (prev_t + txt, prev_h, prev_x1, wx2)
            continue
        filtrados.append((txt, wh, wx1, wx2))

    return limpar_texto(" ".join(t[0] for t in filtrados))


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
            # Descarta cabeçalho corrente (y=23.5) e número de página (y=618.8)
            if y1 < 35.0 or y1 > 605.0:
                continue
            txt = _montar_texto_linha(line.findall("x:word", NS))
            if not txt:
                continue
            # Descarta ornamento tipográfico "M" acima dos títulos e divisor "•" isolado
            if (h >= 30.0 and txt == "M") or (txt == "•" and 180.0 <= x1 <= 240.0):
                continue
            linhas.append(BBoxLine(pi, y1, y2, x1, x2, h, txt))
        linhas.sort(key=lambda ln: (round(ln.y1, 1), ln.x1))
        paginas.append(linhas)
    return paginas


def filtrar_sobrescritos_inline(linhas: list[BBoxLine]) -> list[BBoxLine]:
    """Remove fragmentos sobrescritos isolados no meio do corpo, preservando números de rodapé."""
    linhas_normais = [ln for ln in linhas if ln.h >= 11.0]
    saida: list[BBoxLine] = []
    for ln in linhas:
        if ln.h <= 8.5:
            if any(abs(ln.y1 - other.y1) < 5.0 and 8.8 <= other.h <= 10.6 for other in linhas):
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


# ---------------------------------------------------------------------------
# Deshifenização baseada na frequência lexical da própria obra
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


# ---------------------------------------------------------------------------
# Unidades, blocos e rodapés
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
    grupo: str
    tipo_item: str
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


def separar_rodapes_pagina(linhas: list[BBoxLine], notas_out: list[dict], simples, hifenadas) -> list[BBoxLine]:
    idx_corte = None
    for i, ln in enumerate(linhas):
        if ln.h <= 10.4 and ln.y1 >= 440.0:
            if all(o.h <= 10.6 for o in linhas[i:]):
                idx_corte = i
                break
    if idx_corte is None:
        return linhas

    corpo = linhas[:idx_corte]
    rod_raw = sorted(linhas[idx_corte:], key=lambda o: (o.y1, o.x1))
    # Agrupa linhas na mesma faixa vertical (<= 2.5pt) para garantir número antes do texto
    rod: list[BBoxLine] = []
    grupo_linha: list[BBoxLine] = []
    base_y: float | None = None
    for ln in rod_raw:
        if base_y is None or abs(ln.y1 - base_y) <= 2.5:
            grupo_linha.append(ln)
            if base_y is None:
                base_y = ln.y1
        else:
            rod.extend(sorted(grupo_linha, key=lambda o: o.x1))
            grupo_linha = [ln]
            base_y = ln.y1
    if grupo_linha:
        rod.extend(sorted(grupo_linha, key=lambda o: o.x1))

    atual_num: str | None = None
    atual_txt = ""
    atual_pag = rod[0].pagina
    for ln in rod:
        if ln.h <= 8.5 and re.fullmatch(r"\d{1,3}", ln.texto):
            if atual_txt:
                notas_out.append({"numero": atual_num, "pagina_pdf": atual_pag, "texto": atual_txt})
            atual_num = ln.texto
            atual_txt = ""
            atual_pag = ln.pagina
            continue
        if re.match(r"^(N\.E\.|N\.T\.|Nota da Direção|Nota da Editora|Nota de Allan Kardec)", ln.texto) and atual_num is None:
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


def eh_assinatura(ln: BBoxLine, pag_w: float = 425.0) -> bool:
    if ln.h < 12.0 or ln.h > 15.0:
        return False
    if ln.x1 < 230.0 or len(ln.texto) > 55:
        return False
    if re.match(r"^[(\d•—–]", ln.texto):
        return False
    if ln.texto.endswith((".", "?", "!", ";", ":", ",")):
        return ln.x1 >= 270.0 and bool(re.fullmatch(r"(?:Dr\.\s+)?[A-Z]\.{1,3}", ln.texto))
    return ln.x2 >= 370.0 or ln.x1 >= 270.0


def classificar_bloco_menor(texto: str, bloco_ant: Bloco | None, ln: BBoxLine, prev_ln: BBoxLine | None) -> tuple[str, bool]:
    """Classifica bloco recuado em 11,2 pt (nota vs. citação) e detecta quebra de parágrafo."""
    eh_nota_ini = bool(NOTA_INLINE_RE.match(texto))
    tipo_b = "nota" if eh_nota_ini else (bloco_ant.tipo if (bloco_ant and bloco_ant.tipo in ("nota", "citacao") and prev_ln and prev_ln.pagina == ln.pagina and abs(ln.y1 - prev_ln.y1) <= 17.5) else "citacao")
    if eh_nota_ini:
        return "nota", True
    if bloco_ant is None or bloco_ant.tipo not in ("nota", "citacao"):
        return "citacao", True
    if prev_ln is not None and prev_ln.pagina == ln.pagina:
        dy = ln.y1 - prev_ln.y1
        if dy >= 17.5 or prev_ln.x2 < 345.0:
            return bloco_ant.tipo, True
        return bloco_ant.tipo, False
    # Quebra de página dentro de bloco menor
    if prev_ln is not None and prev_ln.x2 < 350.0 and prev_ln.texto.endswith((".", "?", "!", ":", "”", '"')):
        return bloco_ant.tipo, True
    return bloco_ant.tipo, False


def extrair_texto_corrido(paginas, p_ini, p_fim, uid, grupo, titulo, cfg, notas_out, simples, hifenadas) -> Unidade:
    u = Unidade(id=uid, grupo=grupo, tipo_item="texto", titulo=titulo)
    bloco: Bloco | None = None
    prev_ln: BBoxLine | None = None
    body_x = cfg["body_x"]
    for pi in range(p_ini, p_fim + 1):
        linhas = filtrar_sobrescritos_inline(paginas[pi - 1])
        corpo = separar_rodapes_pagina(linhas, notas_out, simples, hifenadas)
        for ln in corpo:
            # Ignora o cabeçalho principal da seção no topo da primeira página
            if pi == p_ini and ln.h >= 17.0 and re.match(
                r"^(NOTA DA EDITORA|BIOGRAFIA|DISCURSO|AO TÚMULO|PREÂMBULO|POSFÁCIO|APÊNDICE|NOTA EXPLICATIVA)",
                ln.texto, re.I,
            ):
                prev_ln = ln
                continue
            # Subtítulos internos (h >= 15.5)
            if ln.h >= 15.5:
                if bloco is not None and bloco.sub == "subtitulo" and prev_ln is not None and prev_ln.pagina == pi and (ln.y1 - prev_ln.y1) <= 20.0:
                    bloco.texto += " " + ln.texto
                else:
                    bloco = Bloco("texto", ln.texto, [pi], sub="subtitulo")
                    u.blocos.append(bloco)
                prev_ln = ln
                continue
            if eh_assinatura(ln):
                u.blocos.append(Bloco("assinatura", ln.texto, [pi]))
                bloco = None
                prev_ln = ln
                continue
            if cfg["quote_h_range"][0] <= ln.h <= cfg["quote_h_range"][1] and ln.x1 >= body_x + 15:
                tipo_b, novo_par = classificar_bloco_menor(ln.texto, bloco, ln, prev_ln)
                if novo_par:
                    bloco = Bloco(tipo_b, ln.texto, [pi])
                    u.blocos.append(bloco)
                else:
                    bloco.juntar(ln, simples, hifenadas)
                prev_ln = ln
                continue

            # Pergunta/Resposta em biografias (ex.: QEE Biografia p.18)
            if ln.x1 >= body_x + 15 and OP_PERGUNTA_RE.match(ln.texto):
                bloco = Bloco("pergunta", ln.texto, [pi])
                u.blocos.append(bloco)
                prev_ln = ln
                continue
            if ln.x1 >= body_x + 15 and OP_RESPOSTA_RE.match(ln.texto):
                bloco = Bloco("resposta", ln.texto, [pi])
                u.blocos.append(bloco)
                prev_ln = ln
                continue

            # Parágrafo comum
            if bloco is not None and bloco.sub == "subtitulo":
                bloco = None
            novo_par = (
                bloco is None
                or bloco.tipo in ("citacao", "nota")
                or (ln.x1 >= body_x + 15)
            )
            if novo_par:
                bloco = Bloco("texto", ln.texto, [pi])
                u.blocos.append(bloco)
            else:
                bloco.juntar(ln, simples, hifenadas)
            prev_ln = ln
    return u


def unir_linhas_titulo(linhas: list[BBoxLine], idx_ini: int, h_min: float, h_max: float) -> tuple[str, int]:
    """Concatena linhas consecutivas de um título/subtítulo na mesma página."""
    partes = [linhas[idx_ini].texto]
    prev = linhas[idx_ini]
    j = idx_ini + 1
    while j < len(linhas):
        cand = linhas[j]
        if h_min <= cand.h <= h_max and (cand.y1 - prev.y1) <= 38.0:
            partes.append(cand.texto)
            prev = cand
            j += 1
        else:
            break
    return " ".join(partes), j


# ---------------------------------------------------------------------------
# Extração específica: OP (Obras Póstumas)
# ---------------------------------------------------------------------------

def extrair_corpo_op(paginas, cfg, notas, simples, hifenadas) -> tuple[list[dict], list[Unidade], list[Unidade], list[str]]:
    estrutura_partes: list[dict] = []
    unidades: list[Unidade] = []
    preambulos: list[Unidade] = []
    anomalias: list[str] = []

    parte_num = 0
    parte_titulo = ""
    parte_dict: dict | None = None
    cap_num = 0
    cap_titulo = ""
    cap_dict: dict | None = None
    secao = ""
    atual: Unidade | None = None
    bloco: Bloco | None = None
    ultima_item = 0
    sub_idx = 0
    em_numerados = False

    def reg_parte(num: int, tit: str):
        nonlocal parte_num, parte_titulo, parte_dict, cap_num, cap_titulo, cap_dict, secao, atual, bloco
        parte_num, parte_titulo = num, tit
        cap_num = 0
        cap_titulo = ""
        cap_dict = None
        secao = ""
        atual = None
        bloco = None
        parte_dict = {"numero": num, "titulo": tit, "capitulos": []}
        estrutura_partes.append(parte_dict)

    def reg_cap(tit: str, pag: int):
        nonlocal cap_num, cap_titulo, cap_dict, secao, atual, bloco, ultima_item, sub_idx, em_numerados
        cap_num += 1
        cap_titulo = tit
        secao = ""
        atual = None
        bloco = None
        ultima_item = 0
        sub_idx = 0
        # Capítulos 1, 2 e 3 da Primeira Parte têm itens numerados (1..29, 1..61, 1..9)
        em_numerados = (parte_num == 1 and cap_num in (1, 2, 3))
        cap_dict = {"numero": cap_num, "titulo": tit, "pagina_pdf": pag, "secoes": []}
        parte_dict["capitulos"].append(cap_dict)

    def reg_secao(tit: str):
        nonlocal secao
        secao = tit
        if cap_dict is not None and tit not in cap_dict["secoes"]:
            cap_dict["secoes"].append(tit)

    def nova_unidade(tipo_item: str, item: int | None = None, titulo: str | None = None) -> Unidade:
        nonlocal atual, bloco, sub_idx
        sub_idx += 1
        idx_num = item if item is not None else sub_idx
        uid = f"OP-p{parte_num}c{cap_num:02d}-i{idx_num:04d}"
        u = Unidade(
            id=uid, grupo="itens", tipo_item=tipo_item,
            parte=parte_num, parte_titulo=parte_titulo,
            capitulo=cap_num, capitulo_titulo=cap_titulo,
            secao=secao or None, item=item, titulo=titulo,
        )
        unidades.append(u)
        atual = u
        bloco = None
        return u

    body_x = cfg["body_x"]
    prev_ln: BBoxLine | None = None

    for pi in range(cfg["pag_corpo_ini"], cfg["pag_corpo_fim"] + 1):
        linhas = filtrar_sobrescritos_inline(paginas[pi - 1])
        corpo = separar_rodapes_pagina(linhas, notas, simples, hifenadas)
        i = 0
        while i < len(corpo):
            ln = corpo[i]

            # Divisor de Parte (h >= 40)
            if ln.h >= 40.0:
                if "primeira" in ln.texto.lower():
                    reg_parte(1, "Primeira parte")
                elif "segunda" in ln.texto.lower():
                    reg_parte(2, "Segunda parte")
                prev_ln = ln
                i += 1
                continue

            # Título de capítulo (h >= 25)
            if ln.h >= 25.0:
                tit_cap, next_i = unir_linhas_titulo(corpo, i, 25.0, 38.0)
                reg_cap(tit_cap, pi)
                prev_ln = corpo[next_i - 1]
                i = next_i
                continue

            # Subtítulo / Subseção (15.5 <= h <= 20.0)
            if 15.5 <= ln.h <= 20.0:
                tit_sec, next_i = unir_linhas_titulo(corpo, i, 15.5, 20.0)
                # Verifica se é um subtítulo descritivo na abertura do capítulo (antes de qualquer bloco)
                eh_abertura_sem_conteudo = (atual is None or not atual.blocos)
                reg_secao(tit_sec)
                if not em_numerados:
                    # Capítulos com entradas/seções próprias dividem unidade por seção quando já há conteúdo
                    if eh_abertura_sem_conteudo:
                        if atual is not None:
                            atual.titulo = tit_sec
                    else:
                        nova_unidade("texto", titulo=tit_sec)
                bloco = None
                prev_ln = corpo[next_i - 1]
                i = next_i
                continue

            # Itens numerados (OP p1c01: 1..29, p1c02: 1..61, p1c03: 1..9)
            if em_numerados:
                m_it = ITEM_RE.match(ln.texto)
                if m_it and ln.x1 >= body_x + 15 and ln.h >= 12.5:
                    n = int(m_it.group(1))
                    if n == ultima_item + 1:
                        ultima_item = n
                        nova_unidade("item", item=n)
                        bloco = Bloco("texto", ln.texto, [pi])
                        atual.blocos.append(bloco)
                        prev_ln = ln
                        i += 1
                        continue
                # Em p1c03, após o item 9 vem o comentário analítico de Kardec
                if (
                    parte_num == 1
                    and cap_num == 3
                    and ultima_item == 9
                    and atual is not None
                    and atual.item == 9
                    and ln.x1 >= body_x + 15
                    and ln.texto.startswith("A obra do Sr. Perty")
                ):
                    nova_unidade("texto", item=None, titulo="Comentário sobre os homens duplos e Nota da Redação")
                    bloco = Bloco("texto", ln.texto, [pi])
                    atual.blocos.append(bloco)
                    prev_ln = ln
                    i += 1
                    continue

            # Garante unidade aberta em capítulos não numerados (ou preâmbulo antes do item 1 em p1c03)
            if atual is None:
                if cap_num == 0:
                    prev_ln = ln
                    i += 1
                    continue
                if em_numerados:
                    u_pre = Unidade(
                        id=f"OP-p{parte_num}c{cap_num:02d}-intro",
                        grupo="preambulos",
                        tipo_item="texto",
                        parte=parte_num,
                        parte_titulo=parte_titulo,
                        capitulo=cap_num,
                        capitulo_titulo=cap_titulo,
                        secao=secao or None,
                        titulo=cap_titulo,
                    )
                    preambulos.append(u_pre)
                    atual = u_pre
                    bloco = None
                else:
                    tit_u = secao if (secao and parte_num == 2 and cap_num in (1, 4, 5)) else cap_titulo
                    nova_unidade("texto", titulo=tit_u)

            if eh_assinatura(ln):
                atual.blocos.append(Bloco("assinatura", ln.texto, [pi]))
                bloco = None
                prev_ln = ln
                i += 1
                continue

            # Bloco menor (citação ou nota em 11,2 pt)
            if cfg["quote_h_range"][0] <= ln.h <= cfg["quote_h_range"][1] and ln.x1 >= body_x + 15:
                tipo_b, novo_par = classificar_bloco_menor(ln.texto, bloco, ln, prev_ln)
                if novo_par:
                    bloco = Bloco(tipo_b, ln.texto, [pi])
                    atual.blocos.append(bloco)
                else:
                    bloco.juntar(ln, simples, hifenadas)
                prev_ln = ln
                i += 1
                continue

            # Perguntas e Respostas (P. – / R. – / Questão – / Resposta –)
            if ln.x1 >= body_x + 15 and OP_PERGUNTA_RE.match(ln.texto):
                bloco = Bloco("pergunta", ln.texto, [pi])
                atual.blocos.append(bloco)
                prev_ln = ln
                i += 1
                continue
            if ln.x1 >= body_x + 15 and OP_RESPOSTA_RE.match(ln.texto):
                bloco = Bloco("resposta", ln.texto, [pi])
                atual.blocos.append(bloco)
                prev_ln = ln
                i += 1
                continue

            # Parágrafo comum ou continuação
            novo_par = (
                bloco is None
                or bloco.tipo in ("citacao", "nota")
                or (ln.x1 >= body_x + 15)
            )
            if novo_par:
                # Se a linha anterior era uma resposta ou nota e continua em novo parágrafo sem marcador
                bloco = Bloco("texto", ln.texto, [pi])
                atual.blocos.append(bloco)
            else:
                bloco.juntar(ln, simples, hifenadas)
            prev_ln = ln
            i += 1

    # Garante que toda resposta em OP tenha bloco pergunta precedente na mesma unidade
    for u in unidades:
        viu_perg = False
        for idx_b, b in enumerate(u.blocos):
            if b.tipo in ("pergunta", "subpergunta"):
                viu_perg = True
            elif b.tipo == "resposta" and not viu_perg and idx_b > 0:
                ant = u.blocos[idx_b - 1]
                if ant.tipo == "texto" and "?" in ant.texto:
                    ant.tipo = "pergunta"
                    viu_perg = True

    # Validação de sequência dos capítulos numerados
    esperados = {1: 29, 2: 61, 3: 9}
    for c, total in esperados.items():
        encontrados = sorted(u.item for u in unidades if u.parte == 1 and u.capitulo == c and u.item is not None)
        faltam = sorted(set(range(1, total + 1)) - set(encontrados))
        if faltam:
            anomalias.append(f"OP p1c{c:02d} itens faltando (1..{total}): {faltam}")

    return estrutura_partes, unidades, preambulos, anomalias


# ---------------------------------------------------------------------------
# Extração específica: QEE (O que é o Espiritismo)
# ---------------------------------------------------------------------------

def _rotulo_interlocutor(prefixo: str) -> str:
    p = prefixo.rstrip(".").strip()
    if p in ("V", "Visitante"):
        return "Visitante"
    if p in ("Um abade", "Padre"):
        return "Padre"
    if p == "Um livre-pensador":
        return "Livre-pensador"
    return p


def extrair_corpo_qee(paginas, cfg, notas, simples, hifenadas) -> tuple[list[dict], list[Unidade], list[str]]:
    unidades: list[Unidade] = []
    anomalias: list[str] = []
    caps: list[dict] = []

    cap_num = 0
    cap_titulo = ""
    cap_dict: dict | None = None
    dialogo_titulo = ""
    secao = ""

    atual: Unidade | None = None
    bloco: Bloco | None = None
    em_resposta_dialogo = False
    c01_idx = 0
    ultima_item = 0
    em_resumo_cap = False

    def secao_composta() -> str | None:
        if dialogo_titulo and secao and secao != dialogo_titulo:
            return f"{dialogo_titulo} — {secao}"
        return secao or dialogo_titulo or None

    def reg_cap(num: int, tit: str, pag: int):
        nonlocal cap_num, cap_titulo, cap_dict, dialogo_titulo, secao, atual, bloco, em_resposta_dialogo, em_resumo_cap
        cap_num, cap_titulo = num, tit
        dialogo_titulo = ""
        secao = ""
        atual = None
        bloco = None
        em_resposta_dialogo = False
        em_resumo_cap = True
        cap_dict = {"numero": num, "titulo": tit, "pagina_pdf": pag, "secoes": []}
        caps.append(cap_dict)

    def reg_secao(tit: str):
        nonlocal secao
        secao = tit
        if cap_dict is not None and tit not in cap_dict["secoes"]:
            cap_dict["secoes"].append(tit)

    def nova_unidade_qee(uid: str, tipo_item: str, item: int | None = None, titulo: str | None = None) -> Unidade:
        nonlocal atual, bloco, em_resposta_dialogo
        u = Unidade(
            id=uid, grupo="itens", tipo_item=tipo_item,
            parte=1, parte_titulo="O que é o Espiritismo",
            capitulo=cap_num, capitulo_titulo=cap_titulo,
            secao=secao_composta(), item=item, titulo=titulo,
        )
        unidades.append(u)
        atual = u
        bloco = None
        em_resposta_dialogo = False
        return u

    body_x = cfg["body_x"]
    prev_ln: BBoxLine | None = None

    for pi in range(cfg["pag_corpo_ini"], cfg["pag_corpo_fim"] + 1):
        linhas = filtrar_sobrescritos_inline(paginas[pi - 1])
        corpo = separar_rodapes_pagina(linhas, notas, simples, hifenadas)
        i = 0
        while i < len(corpo):
            ln = corpo[i]

            # Marcador "CAPÍTULO I / II / III"
            m_cap = re.match(r"^CAP[ÍI]TULO\s+([IVXL]+)$", ln.texto)
            if m_cap and ln.h <= 14.0 and ln.x1 > 120.0:
                cnum = {"I": 1, "II": 2, "III": 3}[m_cap.group(1)]
                # Lê o título grande (h >= 25) logo abaixo
                j = i + 1
                while j < len(corpo) and corpo[j].h < 25.0:
                    j += 1
                if j < len(corpo):
                    tit_cap, next_i = unir_linhas_titulo(corpo, j, 25.0, 38.0)
                    reg_cap(cnum, tit_cap, pi)
                    prev_ln = corpo[next_i - 1]
                    i = next_i
                    continue

            # Ignora sumário com marcadores "• ... • ..." no topo dos capítulos
            if em_resumo_cap:
                if "•" in ln.texto or (ln.h < 15.0 and ln.x1 > body_x + 4 and not ITEM_RE.match(ln.texto) and not QEE_INTERLOCUTOR_RE.match(ln.texto)):
                    prev_ln = ln
                    i += 1
                    continue
                em_resumo_cap = False

            # Título de diálogo (h >= 18.0 em Cap. I) ou seção (15.5 <= h < 20.0)
            if 15.5 <= ln.h <= 22.0:
                tit_s, next_i = unir_linhas_titulo(corpo, i, 15.5, 22.0)
                if cap_num == 1 and re.match(r"^(Primeiro|Segundo|Terceiro)\s+di[áa]logo", tit_s, re.I):
                    dialogo_titulo = tit_s
                    secao = ""
                    if cap_dict is not None and tit_s not in cap_dict["secoes"]:
                        cap_dict["secoes"].append(tit_s)
                    # Fecha a unidade anterior para que o novo diálogo abra unidade própria
                    atual = None
                    bloco = None
                    em_resposta_dialogo = False
                else:
                    reg_secao(tit_s)
                    if cap_num == 1 and atual is not None and em_resposta_dialogo:
                        # A nova seção temática abrirá uma nova unidade no próximo turno de diálogo
                        atual = None
                        bloco = None
                        em_resposta_dialogo = False
                prev_ln = corpo[next_i - 1]
                i = next_i
                continue

            # --- Capítulo I: Diálogos ---
            if cap_num == 1:
                m_int = QEE_INTERLOCUTOR_RE.match(ln.texto) if ln.x1 >= body_x + 15 else None
                m_ak = QEE_KARDEC_RE.match(ln.texto) if ln.x1 >= body_x + 15 else None

                if m_int:
                    rotulo = _rotulo_interlocutor(m_int.group(1))
                    # Caso especial p.54 ("V. — Seja; tende a bondade...") antes do subtítulo sem resposta intermediária
                    if atual is not None and em_resposta_dialogo and ln.texto.startswith("V. — Seja;"):
                        bloco = Bloco("texto", ln.texto, [pi], sub=rotulo)
                        atual.blocos.append(bloco)
                        prev_ln = ln
                        i += 1
                        continue

                    if atual is None or em_resposta_dialogo:
                        c01_idx += 1
                        tit_u = secao_composta() or dialogo_titulo or cap_titulo
                        nova_unidade_qee(f"QEE-c01-i{c01_idx:04d}", "dialogo", item=c01_idx, titulo=tit_u)
                    bloco = Bloco("pergunta", ln.texto, [pi], sub=rotulo)
                    atual.blocos.append(bloco)
                    prev_ln = ln
                    i += 1
                    continue

                if m_ak:
                    if atual is None:
                        c01_idx += 1
                        tit_u = secao_composta() or dialogo_titulo or cap_titulo
                        nova_unidade_qee(f"QEE-c01-i{c01_idx:04d}", "dialogo", item=c01_idx, titulo=tit_u)
                    em_resposta_dialogo = True
                    bloco = Bloco("resposta", ln.texto, [pi], sub="Allan Kardec")
                    atual.blocos.append(bloco)
                    prev_ln = ln
                    i += 1
                    continue

                if atual is None:
                    c01_idx += 1
                    nova_unidade_qee(f"QEE-c01-i{c01_idx:04d}", "dialogo", item=c01_idx, titulo=secao_composta())

                if cfg["quote_h_range"][0] <= ln.h <= cfg["quote_h_range"][1] and ln.x1 >= body_x + 15:
                    tipo_b, novo_par = classificar_bloco_menor(ln.texto, bloco, ln, prev_ln)
                    if novo_par:
                        bloco = Bloco(tipo_b, ln.texto, [pi])
                        atual.blocos.append(bloco)
                    else:
                        bloco.juntar(ln, simples, hifenadas)
                    prev_ln = ln
                    i += 1
                    continue

                novo_par = (
                    bloco is None
                    or bloco.tipo in ("citacao", "nota")
                    or (ln.x1 >= body_x + 15)
                )
                if novo_par:
                    if em_resposta_dialogo:
                        bloco = Bloco("resposta", ln.texto, [pi], sub="Allan Kardec")
                    else:
                        sub_atual = bloco.sub if bloco else None
                        bloco = Bloco("pergunta" if bloco and bloco.tipo == "pergunta" else "texto", ln.texto, [pi], sub=sub_atual)
                    atual.blocos.append(bloco)
                else:
                    bloco.juntar(ln, simples, hifenadas)
                prev_ln = ln
                i += 1
                continue

            # --- Capítulos II e III: Itens numerados 1..162 ---
            m_it = ITEM_RE.match(ln.texto) if (ln.x1 >= body_x + 15 and ln.h >= 13.0) else None
            if m_it:
                n = int(m_it.group(1))
                if n == ultima_item + 1:
                    ultima_item = n
                    uid = f"QEE-c{cap_num:02d}-i{n:04d}"
                    nova_unidade_qee(uid, "item", item=n, titulo=secao or cap_titulo)
                    tipo_ini = "pergunta" if cap_num == 3 else "texto"
                    bloco = Bloco(tipo_ini, ln.texto, [pi])
                    atual.blocos.append(bloco)
                    prev_ln = ln
                    i += 1
                    continue

            if atual is None:
                prev_ln = ln
                i += 1
                continue

            if cfg["quote_h_range"][0] <= ln.h <= cfg["quote_h_range"][1] and ln.x1 >= body_x + 15:
                tipo_b, novo_par = classificar_bloco_menor(ln.texto, bloco, ln, prev_ln)
                if novo_par:
                    bloco = Bloco(tipo_b, ln.texto, [pi])
                    atual.blocos.append(bloco)
                else:
                    bloco.juntar(ln, simples, hifenadas)
                prev_ln = ln
                i += 1
                continue

            novo_par = (
                bloco is None
                or bloco.tipo in ("citacao", "nota")
                or (ln.x1 >= body_x + 15)
            )
            if novo_par:
                tipo_b = "resposta" if cap_num == 3 else "texto"
                bloco = Bloco(tipo_b, ln.texto, [pi])
                atual.blocos.append(bloco)
            else:
                bloco.juntar(ln, simples, hifenadas)
            prev_ln = ln
            i += 1

    nums = sorted(u.item for u in unidades if u.capitulo in (2, 3) and u.item is not None)
    faltam = sorted(set(range(1, 163)) - set(nums))
    if faltam:
        anomalias.append(f"QEE itens faltando (1..162): {faltam}")

    # Garante que nenhuma unidade de diálogo tenha resposta sem pergunta (ou pergunta sem resposta)
    for u in unidades:
        if u.capitulo == 1:
            tipos = {b.tipo for b in u.blocos}
            if "resposta" in tipos and "pergunta" not in tipos:
                anomalias.append(f"{u.id}: resposta sem pergunta precedente")
            if "pergunta" in tipos and "resposta" not in tipos:
                anomalias.append(f"{u.id}: pergunta sem resposta")

    return [{"numero": 1, "titulo": "O que é o Espiritismo", "capitulos": caps}], unidades, anomalias


# ---------------------------------------------------------------------------
# Serialização e relatório
# ---------------------------------------------------------------------------

def extrair_obra(codigo: str, dir_pdf: Path) -> tuple[dict, list[str]]:
    cfg = CONFIG_OBRAS[codigo]
    pdf = dir_pdf / cfg["pdf"]
    if not pdf.exists():
        raise FileNotFoundError(f"PDF não encontrado: {pdf}")

    paginas = ler_paginas_bbox(pdf)
    simples, hifenadas = construir_vocabulario(paginas)
    notas: list[dict] = []

    textos_aux: list[Unidade] = []
    for uid, grupo, titulo, p1, p2 in cfg["auxiliares_iniciais"]:
        textos_aux.append(extrair_texto_corrido(paginas, p1, p2, uid, grupo, titulo, cfg, notas, simples, hifenadas))

    if codigo == "OP":
        estrutura_partes, unidades, preambulos, anomalias = extrair_corpo_op(paginas, cfg, notas, simples, hifenadas)
        textos_aux.extend(preambulos)
    else:
        estrutura_partes, unidades, anomalias = extrair_corpo_qee(paginas, cfg, notas, simples, hifenadas)

    for uid, grupo, titulo, p1, p2 in cfg["auxiliares_finais"]:
        textos_aux.append(extrair_texto_corrido(paginas, p1, p2, uid, grupo, titulo, cfg, notas, simples, hifenadas))

    # Verifica blocos vazios e unicidade de IDs
    uids_vistos: set[str] = set()
    for u in unidades + textos_aux:
        if u.id in uids_vistos:
            anomalias.append(f"{u.id}: ID de unidade duplicado")
        uids_vistos.add(u.id)
        for b in u.blocos:
            if not b.texto.strip():
                anomalias.append(f"{u.id}: bloco vazio detectado")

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
            ant_key = None
            for b in u.blocos:
                if b.tipo == "assinatura":
                    linhas_md += [f"— *{b.texto}*", ""]
                    ant_key = None
                    continue
                rot = TIPOS_ROTULO.get(b.tipo, b.tipo.title())
                if b.sub and b.sub != "subtitulo":
                    rot = f"{rot} ({b.sub})"
                key = (b.tipo, b.sub)
                if key != ant_key or (b.tipo in ("pergunta", "resposta") and (OP_PERGUNTA_RE.match(b.texto) or OP_RESPOSTA_RE.match(b.texto))):
                    linhas_md += [f"### {rot}", ""]
                linhas_md += [b.texto, ""]
                ant_key = key
            (saida / "itens" / f"{u.id}.md").write_text("\n".join(fm + linhas_md), encoding="utf-8")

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

    por_tipo = collections.Counter(b.tipo for u in unidades for b in u.blocos)
    total_blocos = sum(len(u.blocos) for u in unidades) + sum(len(u.blocos) for u in textos_aux) + len(notas)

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
    return {
        "obra": codigo,
        "unidades": len(unidades),
        "aux": len(textos_aux),
        "notas": len(notas),
        "blocos": total_blocos,
        "anomalias": len(anomalias),
    }, anomalias


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--obras", nargs="+", default=["OP", "QEE"], choices=list(CONFIG_OBRAS))
    ap.add_argument("--pdf-dir", type=Path, default=None, help="Diretório contendo OP_Obras_Postumas.pdf e QEE_O_que_e_o_Espiritismo.pdf")
    args = ap.parse_args()

    dir_pdf = localizar_dir_pdf(args.pdf_dir)
    algum_erro = False
    for cod in args.obras:
        info, anoms = extrair_obra(cod, dir_pdf)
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
