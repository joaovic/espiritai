#!/usr/bin/env python3
"""Extrai *O Livro dos Espíritos* (PDF FEB, trad. Guillon Ribeiro) para a Camada 0.

Gera, em ``fontes/LE/``:

* ``questoes/qNNNN.md``  – uma questão por arquivo (frontmatter + blocos literais);
* ``textos/*.md``        – Introdução, Prolegômenos, Conclusão, capítulos sem
                           questões e notas da editora;
* ``le.jsonl``           – as mesmas questões em JSON (uma por linha), para o app;
* ``estrutura.json``     – partes, capítulos e seções (do Sumário);
* ``relatorio.txt``      – estatísticas e anomalias da extração.

A extração é determinística: rodar de novo sobre o mesmo PDF produz os mesmos
arquivos. O texto é mantido literal (inclusive a ortografia da edição); só se
corrigem artefatos do PDF (hifenização de fim de linha, hífen "mole" e espaços
espúrios em palavras grifadas, como "Espír itos").

Uso:
    python3 ferramentas/extrair_le.py [--pdf CAMINHO] [--saida DIR]
"""

from __future__ import annotations

import argparse
import collections
import difflib
import hashlib
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PDF_PADRAO = RAIZ / "fontes" / "pdf" / "O Livro dos Espiritos.pdf"
SAIDA_PADRAO = RAIZ / "fontes" / "LE"

FONTE = {
    "obra": "LE",
    "titulo": "O Livro dos Espíritos",
    "titulo_original": "Le Livre des Esprits",
    "autor": "Allan Kardec",
    "lancamento_original": "1857-04-18",
    "edicao_base_original": "2ª edição francesa (março de 1860), definitiva",
    "traducao": "Guillon Ribeiro",
    "editora": "FEB – Federação Espírita Brasileira",
    "versao_digital": "L. Neilmoris (2007)",
    "observacao": (
        "Páginas citadas são as do PDF. A numeração das questões é estável entre "
        "edições e traduções; use-a como chave de citação."
    ),
}

PARTES = {"PRIMEIRA": 1, "SEGUNDA": 2, "TERCEIRA": 3, "QUARTA": 4}
ROMANOS = {"I": 1, "V": 5, "X": 10, "L": 50}

# Itens numerados de O Livro dos Espíritos que são exposições de Kardec (não pergunta-resposta):
# 59 (Considerações bíblicas), 100–113 (Escala espírita), 222 (Considerações sobre a pluralidade
# das existências), 257 (Ensaio teórico da sensação), 455 (Resumo teórico do sonambulismo),
# 872 (Resumo teórico do móvel das ações humanas).
EXPOSICOES = {59, *range(100, 114), 222, 257, 455, 872}

CABECALHO_RE = re.compile(r"^\s*\d+\s+–\s+(Allan Kar ?dec|O LIVRO DOS ESPÍRITOS)\s*$")
QUESTAO_RE = re.compile(r"^(\d{1,4})\.\s*([^\d\s].*)$")
SUBPERGUNTA_RE = re.compile(r"^([a-z])\)\s*—\s*(.*)$")
SUBPERGUNTA_TRAV_RE = re.compile(r"^—\s+(\S.*)$")
ASSINATURA_RE = re.compile(r"^[A-ZÀ-Ú]{2,}[A-ZÀ-Ú\s,.-]*(?:\s+apóstolo)?\.?$")
PERGUNTA_RESP_INLINE_RE = re.compile(r"^(.*?\?)\s+(“.*)$")
ROMANO_RE = re.compile(r"^[IVXL]+$")
CAPITULO_RE = re.compile(r"^CAPÍTULO\s+([IVXL]+)$")
PARTE_RE = re.compile(r"^PARTE\s+(PRIMEIRA|SEGUNDA|TERCEIRA|QUARTA)$")
SUMARIO_CAP_RE = re.compile(r"^CAPÍTULO\s+([IVXL]+)\s*[-­–]\s*(.+?)\s+(\d+)$")
SUMARIO_SEC_RE = re.compile(r"^(.+?)\s+(\d+)$")

TIPOS_ROTULO = {
    "pergunta": "Pergunta",
    "subpergunta": "Pergunta complementar",
    "resposta": "Resposta dos Espíritos",
    "comentario": "Comentário de Kardec",
    "exposicao": "Exposição",
    "assinatura": "Assinatura",
    "texto": "Texto",
}


def romano(s: str) -> int:
    total, anterior = 0, 0
    for ch in reversed(s):
        v = ROMANOS[ch]
        total += -v if v < anterior else v
        anterior = max(anterior, v)
    return total


def sem_acento(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c))


def chave(s: str) -> str:
    """Normaliza títulos para comparação (sem acento, caixa, pontuação, espaços)."""
    s = sem_acento(s).casefold()
    s = re.sub(r"[^a-z0-9]+", "", s)
    return s


def maiusculo(s: str) -> bool:
    letras = [c for c in s if c.isalpha()]
    return bool(letras) and all(c.isupper() for c in letras)


# ---------------------------------------------------------------------------
# Leitura do PDF
# ---------------------------------------------------------------------------

def ler_paginas(pdf: Path) -> list[list[str]]:
    if not shutil.which("pdftotext"):
        sys.exit("pdftotext não encontrado (pacote poppler-utils).")
    texto = subprocess.run(
        ["pdftotext", "-layout", str(pdf), "-"],
        check=True, capture_output=True, text=True,
    ).stdout
    texto = texto.replace("\u00ad", "-").replace("\u037e", ";").replace("\r", "")
    return [p.split("\n") for p in texto.split("\f")]


@dataclass
class Linha:
    pagina: int
    texto: str          # com recuo original (rstrip)

    @property
    def limpa(self) -> str:
        return self.texto.strip()

    @property
    def recuo(self) -> int:
        return len(self.texto) - len(self.texto.lstrip(" "))


def separar_rodapes(paginas: list[list[str]]):
    """Remove cabeçalhos e notas de rodapé; devolve linhas do corpo e notas."""
    corpo: list[Linha] = []
    notas = []
    proxima_nota = 1
    for i, linhas in enumerate(paginas):
        pag = i + 1
        linhas = [l.rstrip() for l in linhas]
        # cabeçalho: primeira linha não vazia
        for j, l in enumerate(linhas):
            if l.strip():
                if CABECALHO_RE.match(l):
                    linhas[j] = ""
                break
        # rodapé: linha contendo só o número da próxima nota, no início da linha
        corte = None
        for j, l in enumerate(linhas):
            if re.fullmatch(r"\d{1,2}", l) and int(l) == proxima_nota:
                corte = j
        if corte is not None:
            paras: list[str] = []
            for x in linhas[corte + 1:]:
                if not x.strip():
                    continue
                rec = len(x) - len(x.lstrip(" "))
                s = x.strip()
                if not paras or rec >= 6:
                    paras.append(s)
                elif paras[-1].endswith("-"):
                    paras[-1] += s
                else:
                    paras[-1] += " " + s
            notas.append({"numero": proxima_nota, "pagina_pdf": pag, "texto": "\n\n".join(paras)})
            proxima_nota += 1
            linhas = linhas[:corte]
        corpo.extend(Linha(pag, l) for l in linhas)
    return corpo, notas


# ---------------------------------------------------------------------------
# Sumário
# ---------------------------------------------------------------------------

def ler_sumario(corpo: list[Linha], ultima_pagina: int = 10):
    partes = []
    parte = None
    capitulo = None
    linhas = [l for l in corpo if 6 <= l.pagina <= ultima_pagina and l.limpa]
    k = 0
    while k < len(linhas):
        t = linhas[k].limpa
        m = PARTE_RE.match(t)
        if m:
            titulo = linhas[k + 1].limpa if k + 1 < len(linhas) else ""
            parte = {"numero": PARTES[m.group(1)], "titulo": titulo, "capitulos": []}
            partes.append(parte)
            k += 2
            continue
        m = SUMARIO_CAP_RE.match(t)
        if m and parte is not None:
            capitulo = {
                "numero": romano(m.group(1)),
                "titulo": m.group(2).strip(),
                "pagina_pdf": int(m.group(3)),
                "secoes": [],
            }
            parte["capitulos"].append(capitulo)
        elif capitulo is not None and linhas[k].recuo > 0 and not t.startswith("Conclusão"):
            m = SUMARIO_SEC_RE.match(t)
            if m:
                capitulo["secoes"].append({"titulo": m.group(1).strip(), "pagina_pdf": int(m.group(2))})
        k += 1
    return partes


# ---------------------------------------------------------------------------
# Parágrafos
# ---------------------------------------------------------------------------

@dataclass
class Bloco:
    tipo: str
    texto: str
    paginas: list[int]
    sub: str | None = None

    def juntar(self, linha: Linha):
        t = linha.limpa
        if self.texto.endswith("-"):
            self.texto += t          # hifenização de fim de linha (mantém o hífen)
        else:
            self.texto += " " + t
        if linha.pagina not in self.paginas:
            self.paginas.append(linha.pagina)


@dataclass
class Unidade:
    """Uma questão ou um texto corrido (introdução, capítulo sem questões...)."""
    tipo: str                    # questao | texto
    chave: str
    parte: int | None = None
    capitulo: int | None = None
    secao: str | None = None
    numero: int | None = None
    item: str | None = None      # item romano em textos
    blocos: list[Bloco] = field(default_factory=list)

    def paginas(self) -> list[int]:
        ps = sorted({p for b in self.blocos for p in b.paginas})
        return ps


# ---------------------------------------------------------------------------
# Correção de espaços espúrios em palavras grifadas ("Espír itos")
# ---------------------------------------------------------------------------

PALAVRA_RE = re.compile(r"[A-Za-zÀ-ÿ]+")
ARTEFATO_RE = re.compile(r"\b([A-Za-zÀ-ÿ]*r) ([a-zà-ÿ]+)\b")
ARTEFATO_3P_RE = re.compile(r"\b([A-Za-zÀ-ÿ]+) ([bcdfghjklmnpqrstvwxz]) ([a-zà-ÿ]+)\b")
ARTEFATO_CAP_RE = re.compile(r"\b([BCDFGHJKLMNPQRSTVWXZ]) ([a-zà-ÿ]{2,})\b")

# Artefatos pontuais conhecidos desta digitalização em palavras fora do vocabulário de alta frequência.
CORRECOES_PONTUAIS = (
    ("a s preocupações", "as preocupações"),
    ("Int r odução", "Introdução"),
    ("pr imár ia", "primária"),
    ("pr imeir a", "primeira"),
    ("pr emièr e", "première"),
    ("pr emier", "premier"),
    ("ièr e", "ière"),
)


def corrigir_artefatos(unidades: list[Unidade], extras: list[str]):
    contagem = collections.Counter()
    for u in unidades:
        for b in u.blocos:
            contagem.update(w.lower() for w in PALAVRA_RE.findall(b.texto))
    for e in extras:
        contagem.update(w.lower() for w in PALAVRA_RE.findall(e))

    trocas = collections.Counter()

    def corrigir(texto: str) -> str:
        for antigo, novo in CORRECOES_PONTUAIS:
            if antigo in texto:
                trocas[f"{antigo} -> {novo}"] += texto.count(antigo)
                texto = texto.replace(antigo, novo)

        def sub_3p(m):
            a, b, c = m.group(1), m.group(2), m.group(3)
            junto = (a + b + c).lower()
            if contagem[junto] >= 2:
                trocas[f"{a} {b} {c} -> {a}{b}{c}"] += 1
                return a + b + c
            return m.group(0)

        texto = ARTEFATO_3P_RE.sub(sub_3p, texto)

        def sub_cap(m):
            a, b = m.group(1), m.group(2)
            junto = (a + b).lower()
            if contagem[junto] >= 2:
                trocas[f"{a} {b} -> {a}{b}"] += 1
                return a + b
            return m.group(0)

        texto = ARTEFATO_CAP_RE.sub(sub_cap, texto)

        for _ in range(4):  # palavras com vários artefatos: "pr imár ia"
            def sub(m):
                esq, dir_ = m.group(1), m.group(2)
                # Nunca juntar duas palavras reais frequentes (ex.: "for a" -> "fora")
                if contagem[esq.lower()] > 2 and contagem[dir_.lower()] > 2:
                    return m.group(0)
                junto = (esq + dir_).lower()
                if contagem[junto] >= 2 and contagem[junto] > contagem[esq.lower()]:
                    trocas[f"{esq} {dir_} -> {esq}{dir_}"] += 1
                    return esq + dir_
                # fragmento intermediário: "pr imár" -> "primár" (depois "primária")
                if len(esq) <= 4 and contagem[esq.lower()] <= 3 and any(
                    contagem[k] >= 2
                    for k in (junto + "ia", junto + "io", junto + "a", junto + "e", junto + "o")
                ):
                    trocas[f"{esq} {dir_} -> {esq}{dir_}"] += 1
                    return esq + dir_
                return m.group(0)
            novo = ARTEFATO_RE.sub(sub, texto)
            if novo == texto:
                break
            texto = novo
        return texto

    for u in unidades:
        for b in u.blocos:
            b.texto = corrigir(b.texto)
    return corrigir, trocas


# ---------------------------------------------------------------------------
# Análise do corpo
# ---------------------------------------------------------------------------

def analisar(corpo: list[Linha], sumario):
    unidades: list[Unidade] = []
    anomalias: list[str] = []

    secoes_por_cap = {
        (p["numero"], c["numero"]): {chave(s["titulo"]): s["titulo"] for s in c["secoes"]}
        for p in sumario for c in p["capitulos"]
    }

    regiao = None            # introducao | prolegomenos | partes | conclusao | notas
    parte = capitulo = None
    secao = None
    preambulo = False
    ultimo_maiusculo: list[str] = []
    atual: Unidade | None = None
    bloco: Bloco | None = None
    ultima_q = 0
    sub_atual = None
    em_comentario = False

    def nova_unidade(**kw) -> Unidade:
        nonlocal atual, bloco, sub_atual, em_comentario
        atual = Unidade(**kw)
        unidades.append(atual)
        bloco = None
        sub_atual = None
        em_comentario = False
        return atual

    def novo_bloco(tipo: str, texto: str, pag: int):
        nonlocal bloco
        if atual is None:
            nova_unidade(tipo="texto", chave=f"solto-{pag}")
        bloco = Bloco(tipo, texto.strip(), [pag], sub_atual)
        atual.blocos.append(bloco)

    def casar_secao(linhas: list[str], difuso: bool = False) -> str | None:
        tabela = secoes_por_cap.get((parte, capitulo), {})
        if not tabela:
            return None
        for n in range(len(linhas), 0, -1):
            alvo = chave(" ".join(linhas[-n:]))
            if alvo in tabela:
                return tabela[alvo]
        if difuso:
            melhor_r, melhor_t = 0.0, None
            for n in range(min(len(linhas), 3), 0, -1):
                alvo = chave(" ".join(linhas[-n:]))
                for k, titulo in tabela.items():
                    r = difflib.SequenceMatcher(None, alvo, k).ratio()
                    if r > melhor_r:
                        melhor_r, melhor_t = r, titulo
            if melhor_r >= 0.80:
                return melhor_t
        return None

    def descarregar_maiusculas(pendentes: list[tuple[int, int, str]]):
        nonlocal secao, bloco
        if not pendentes:
            return
        textos_p = [x[2] for x in pendentes]
        s = casar_secao(textos_p, difuso=True)
        if s:
            secao = s
            bloco = None
            return
        # se não está no sumário, pode ser assinatura ("SÃO LUÍS") ou subtítulo interno
        if len(pendentes) == 1 and pendentes[0][1] > 10 and len(textos_p[0]) < 60:
            novo_bloco("assinatura", textos_p[0], pendentes[0][0])
            bloco = None
            return
        junto = " ".join(textos_p)
        pag0 = pendentes[0][0]
        anomalias.append(f"p.{pag0}: cabeçalho em maiúsculas fora do sumário (P{parte}C{capitulo}): {junto!r}")
        secao = junto.title() if len(junto) < 120 else secao
        bloco = None

    pendentes_maiusculas: list[tuple[int, int, str]] = []

    for linha in corpo:
        if linha.pagina < 11:
            continue
        t = linha.limpa
        if not t:
            continue

        # --- mudanças de região --------------------------------------------
        if t == "INTRODUÇÃO AO ESTUDO DA":
            descarregar_maiusculas(pendentes_maiusculas); pendentes_maiusculas = []
            regiao = "introducao"
            nova_unidade(tipo="texto", chave="introducao")
            continue
        if regiao == "introducao" and t == "DOUTRINA ESPÍRITA" and not atual.blocos:
            continue
        if t == "PROLEGÔMENOS":
            descarregar_maiusculas(pendentes_maiusculas); pendentes_maiusculas = []
            regiao = "prolegomenos"
            nova_unidade(tipo="texto", chave="prolegomenos")
            continue
        m = PARTE_RE.match(t)
        if m:
            descarregar_maiusculas(pendentes_maiusculas); pendentes_maiusculas = []
            regiao = "partes"
            parte, capitulo, secao = PARTES[m.group(1)], None, None
            preambulo = True
            ultimo_maiusculo = []
            atual, bloco = None, None
            continue
        if t == "CONCLUSÃO":
            descarregar_maiusculas(pendentes_maiusculas); pendentes_maiusculas = []
            regiao = "conclusao"
            nova_unidade(tipo="texto", chave="conclusao")
            continue
        if t.startswith("NOTA ESPECIAL"):
            descarregar_maiusculas(pendentes_maiusculas); pendentes_maiusculas = []
            if regiao != "notas":
                regiao = "notas"
                nova_unidade(tipo="texto", chave="notas_editora")
            novo_bloco("texto", t, linha.pagina)
            continue
        if regiao is None:
            continue

        # --- textos corridos com itens romanos -----------------------------
        if regiao in ("introducao", "prolegomenos", "conclusao", "notas"):
            if ROMANO_RE.match(t) and linha.recuo > 10:
                base = atual.chave.split("#")[0]
                nova_unidade(tipo="texto", chave=f"{base}#{t}", item=t)
                continue
            if maiusculo(t) and linha.recuo > 10 and len(t) < 60:
                novo_bloco("assinatura", t, linha.pagina)
                bloco = None
                continue
            if bloco is None or linha.recuo >= 4:
                novo_bloco("texto", t, linha.pagina)
            else:
                bloco.juntar(linha)
            continue

        # --- partes / capítulos -------------------------------------------
        m = CAPITULO_RE.match(t)
        if m:
            descarregar_maiusculas(pendentes_maiusculas); pendentes_maiusculas = []
            capitulo = romano(m.group(1))
            secao = None
            preambulo = True
            ultimo_maiusculo = []
            atual, bloco = None, None
            continue

        if preambulo:
            if t in ("·", "•") or maiusculo(t):
                ultimo_maiusculo.append(t)
                continue
            preambulo = False
            # a última linha em maiúsculas antes do conteúdo é a primeira seção
            secao = casar_secao(ultimo_maiusculo, difuso=True) or secao
            ultimo_maiusculo = []
            if not QUESTAO_RE.match(t):
                nova_unidade(
                    tipo="texto", chave=f"P{parte}C{capitulo:02d}",
                    parte=parte, capitulo=capitulo, secao=secao,
                )

        # cabeçalho de seção (possivelmente em várias linhas) ou assinatura
        if maiusculo(t) and not QUESTAO_RE.match(t):
            pendentes_maiusculas.append((linha.pagina, linha.recuo, t))
            s = casar_secao([x[2] for x in pendentes_maiusculas])
            if s:
                secao = s
                pendentes_maiusculas = []
                bloco = None
            continue

        if pendentes_maiusculas:
            descarregar_maiusculas(pendentes_maiusculas)
            pendentes_maiusculas = []

        # assinatura com qualificador em minúsculas (ex.: "PAULO, apóstolo.")
        if (
            atual is not None and atual.tipo == "questao"
            and bloco is not None and bloco.tipo == "resposta"
            and linha.recuo > 15 and len(t) < 50 and ASSINATURA_RE.match(t)
        ):
            novo_bloco("assinatura", t, linha.pagina)
            bloco = None
            continue

        m = QUESTAO_RE.match(t)
        if m:
            n = int(m.group(1))
            esperado = ultima_q + 1
            if n == esperado or (ultima_q == 1010 and n == 1012):
                ultima_q = n
                nova_unidade(
                    tipo="questao", chave=f"q{n:04d}", numero=n,
                    parte=parte, capitulo=capitulo, secao=secao,
                )
                corpo_q = m.group(2)
                if n in EXPOSICOES:
                    novo_bloco("exposicao", corpo_q, linha.pagina)
                else:
                    mi = PERGUNTA_RESP_INLINE_RE.match(corpo_q)
                    if mi:
                        novo_bloco("pergunta", mi.group(1), linha.pagina)
                        novo_bloco("resposta", mi.group(2), linha.pagina)
                    else:
                        novo_bloco("pergunta", corpo_q, linha.pagina)
                continue
            if n < ultima_q or n > ultima_q + 5:
                pass  # número no meio do texto (lista, data...): trata como texto
            else:
                anomalias.append(f"p.{linha.pagina}: questão {n} fora de sequência (esperada {esperado})")

        m = SUBPERGUNTA_RE.match(t)
        if m and atual is not None and atual.tipo == "questao" and atual.numero not in EXPOSICOES:
            sub_atual = m.group(1)
            em_comentario = False
            novo_bloco("subpergunta", m.group(2), linha.pagina)
            continue

        m = SUBPERGUNTA_TRAV_RE.match(t)
        if m and atual is not None and atual.tipo == "questao" and atual.numero not in EXPOSICOES and linha.recuo >= 4:
            sub_atual = "—"
            em_comentario = False
            novo_bloco("subpergunta", m.group(1), linha.pagina)
            continue

        abre_resposta_sem_recuo = (
            bloco is not None
            and bloco.tipo in ("pergunta", "subpergunta")
            and t.startswith(("“", '"'))
        )
        if bloco is None or linha.recuo >= 4 or abre_resposta_sem_recuo:
            if atual is None:
                nova_unidade(
                    tipo="texto", chave=f"P{parte}C{capitulo:02d}",
                    parte=parte, capitulo=capitulo, secao=secao,
                )
            if atual.tipo == "texto":
                tipo = "texto"
            elif atual.numero in EXPOSICOES:
                tipo = "exposicao"
            elif em_comentario:
                # Citações entre aspas dentro do comentário de Kardec permanecem comentário
                tipo = "comentario"
            elif t.startswith(("“", '"')):
                tipo = "resposta"
            else:
                tipo = "comentario"
                em_comentario = True
            novo_bloco(tipo, t, linha.pagina)
        else:
            bloco.juntar(linha)

    descarregar_maiusculas(pendentes_maiusculas)

    # Pós-ajuste:
    # 1) se uma pergunta e a resposta ficaram coladas na mesma linha;
    # 2) se o PDF omitiu as aspas de abertura na resposta (ex.: q0969).
    for u in unidades:
        if u.tipo == "questao" and u.numero not in EXPOSICOES:
            novos: list[Bloco] = []
            for b in u.blocos:
                if b.tipo in ("pergunta", "subpergunta"):
                    mi = PERGUNTA_RESP_INLINE_RE.match(b.texto)
                    if mi:
                        novos.append(Bloco(b.tipo, mi.group(1), list(b.paginas), b.sub))
                        novos.append(Bloco("resposta", mi.group(2), list(b.paginas), b.sub))
                        continue
                novos.append(b)
            u.blocos = novos
            for i, b in enumerate(u.blocos):
                if (
                    b.tipo == "comentario"
                    and i > 0
                    and u.blocos[i - 1].tipo in ("pergunta", "subpergunta")
                    and b.texto.endswith("”")
                    and b.texto.count("”") > b.texto.count("“")
                ):
                    b.tipo = "resposta"

    return unidades, anomalias


# ---------------------------------------------------------------------------
# Escrita
# ---------------------------------------------------------------------------

def yaml_str(s) -> str:
    return json.dumps(s, ensure_ascii=False)


def titulo_parte_cap(sumario, parte, capitulo):
    for p in sumario:
        if p["numero"] == parte:
            for c in p["capitulos"]:
                if c["numero"] == capitulo:
                    return p["titulo"], c["titulo"]
            return p["titulo"], None
    return None, None


def blocos_md(blocos: list[Bloco]) -> list[str]:
    linhas = []
    anterior = None
    for b in blocos:
        rot = TIPOS_ROTULO[b.tipo]
        if b.tipo == "subpergunta":
            rot = f"Pergunta complementar {b.sub})" if b.sub and b.sub != "—" else "Pergunta complementar"
        if b.tipo == "assinatura":
            linhas += [f"— *{b.texto}*", ""]
            anterior = None
            continue
        if (b.tipo, b.sub) != anterior or b.tipo in ("pergunta", "subpergunta"):
            linhas += [f"### {rot}", ""]
        linhas += [b.texto, ""]
        anterior = (b.tipo, b.sub)
    return linhas


def escrever(saida: Path, pdf: Path, sumario, unidades, notas, anomalias, trocas):
    questoes = [u for u in unidades if u.tipo == "questao"]
    textos = [u for u in unidades if u.tipo == "texto"]

    if saida.exists():
        for sub in ("questoes", "textos"):
            shutil.rmtree(saida / sub, ignore_errors=True)
    (saida / "questoes").mkdir(parents=True, exist_ok=True)
    (saida / "textos").mkdir(parents=True, exist_ok=True)

    sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
    fonte = dict(FONTE, pdf=pdf.name, pdf_sha256=sha)
    (saida / "fonte.json").write_text(json.dumps(fonte, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (saida / "estrutura.json").write_text(
        json.dumps({"obra": "LE", "partes": sumario}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    with (saida / "le.jsonl").open("w", encoding="utf-8") as jl:
        for u in questoes:
            pt, ct = titulo_parte_cap(sumario, u.parte, u.capitulo)
            ident = f"LE-q{u.numero:04d}"
            tipo_item = "exposicao" if u.numero in EXPOSICOES else "questao"
            registro = {
                "id": ident, "obra": "LE", "questao": u.numero, "tipo_item": tipo_item,
                "parte": u.parte, "parte_titulo": pt,
                "capitulo": u.capitulo, "capitulo_titulo": ct,
                "secao": u.secao, "paginas_pdf": u.paginas(),
                "traducao": FONTE["traducao"],
                "blocos": [
                    {"id": f"{ident}-{i}", "tipo": b.tipo, "sub": b.sub, "texto": b.texto, "paginas_pdf": b.paginas}
                    for i, b in enumerate(u.blocos, 1)
                ],
            }
            jl.write(json.dumps(registro, ensure_ascii=False) + "\n")

            fm = [
                "---",
                f"id: {ident}",
                "obra: LE",
                f"questao: {u.numero}",
                f"tipo_item: {tipo_item}",
                f"parte: {u.parte}",
                f"parte_titulo: {yaml_str(pt)}",
                f"capitulo: {u.capitulo}",
                f"capitulo_titulo: {yaml_str(ct)}",
                f"secao: {yaml_str(u.secao)}",
                f"paginas_pdf: {u.paginas()}",
                f"traducao: {yaml_str(FONTE['traducao'] + ' (FEB)')}",
                "---",
                "",
                f"# LE {u.numero}",
                "",
            ]
            (saida / "questoes" / f"q{u.numero:04d}.md").write_text(
                "\n".join(fm + blocos_md(u.blocos)), encoding="utf-8"
            )

    agrupados = collections.OrderedDict()
    for u in textos:
        base = u.chave.split("#")[0]
        agrupados.setdefault(base, []).append(u)

    with (saida / "textos.jsonl").open("w", encoding="utf-8") as tjl:
        for base, us in agrupados.items():
            u0 = us[0]
            titulo = {
                "introducao": "Introdução ao estudo da Doutrina Espírita",
                "prolegomenos": "Prolegômenos",
                "conclusao": "Conclusão",
                "notas_editora": "Notas da editora (FEB)",
            }.get(base)
            if titulo is None and u0.parte:
                _, ct = titulo_parte_cap(sumario, u0.parte, u0.capitulo)
                titulo = f"Nota introdutória — Parte {u0.parte}, Capítulo {u0.capitulo} ({ct})"
            pags = sorted({p for x in us for p in x.paginas()})
            linhas = ["---", f"id: LE-{base}", "obra: LE", f"titulo: {yaml_str(titulo)}",
                      f"paginas_pdf: {pags}", "---", "", f"# {titulo}", ""]
            for u in us:
                if u.item:
                    linhas += [f"## {u.item}", ""]
                linhas += blocos_md(u.blocos)
                tjl.write(json.dumps({
                    "id": f"LE-{u.chave}", "obra": "LE", "grupo": base,
                    "titulo": titulo, "item": u.item, "parte": u.parte,
                    "capitulo": u.capitulo, "paginas_pdf": u.paginas(),
                    "traducao": FONTE["traducao"],
                    "blocos": [
                        {"id": f"LE-{u.chave}-{i}", "tipo": b.tipo, "texto": b.texto, "paginas_pdf": b.paginas}
                        for i, b in enumerate(u.blocos, 1)
                    ],
                }, ensure_ascii=False) + "\n")
            (saida / "textos" / f"{base}.md").write_text("\n".join(linhas), encoding="utf-8")

        for n in notas:
            tjl.write(json.dumps({
                "id": f"LE-rodape-{n['numero']}", "obra": "LE", "grupo": "rodapes",
                "titulo": f"Nota de rodapé {n['numero']}", "item": str(n["numero"]),
                "paginas_pdf": [n["pagina_pdf"]], "traducao": FONTE["traducao"],
                "blocos": [{"id": f"LE-rodape-{n['numero']}-1", "tipo": "nota", "texto": n["texto"], "paginas_pdf": [n["pagina_pdf"]]}],
            }, ensure_ascii=False) + "\n")

    rod = ["---", "id: LE-rodapes", "obra: LE", "titulo: \"Notas de rodapé\"", "---", "", "# Notas de rodapé", ""]
    for n in notas:
        rod += [f"## Nota {n['numero']} (p. {n['pagina_pdf']} do PDF)", "", n["texto"], ""]
    (saida / "textos" / "rodapes.md").write_text("\n".join(rod), encoding="utf-8")

    # relatório
    numeros = [u.numero for u in questoes]
    faltando = sorted(set(range(1, 1020)) - set(numeros) - {1011})
    sem_resposta = [
        u.numero for u in questoes
        if u.numero not in EXPOSICOES and not any(b.tipo == "resposta" for b in u.blocos)
    ]
    por_tipo = collections.Counter(b.tipo for u in questoes for b in u.blocos)
    rel = [
        f"PDF: {pdf.name}  sha256={sha}",
        f"Itens numerados extraídos: {len(questoes)} (esperado: 1018; a nº 1011 não existe no original)",
        f"  Questões (pergunta/resposta): {len(questoes) - len(EXPOSICOES)}",
        f"  Exposições numeradas de Kardec: {len(EXPOSICOES)} -> {sorted(EXPOSICOES)}",
        f"Faltando: {faltando or 'nenhuma'}",
        f"Questões (não-exposições) sem bloco 'resposta': {len(sem_resposta)} -> {sem_resposta}",
        f"Blocos por tipo (itens numerados): {dict(por_tipo)}",
        f"Textos auxiliares: {list(agrupados)} + rodapes ({len(notas)} notas)",
        f"Correções de artefatos do PDF: {sum(trocas.values())}",
    ]
    rel += [f"  {k}  x{v}" for k, v in trocas.most_common()]
    rel += ["Anomalias:"] + [f"  {a}" for a in anomalias] if anomalias else ["Anomalias: nenhuma"]
    (saida / "relatorio.txt").write_text("\n".join(rel) + "\n", encoding="utf-8")
    print("\n".join(rel[:9]))
    print(f"Anomalias: {len(anomalias)}  (detalhes em {saida.relative_to(RAIZ)}/relatorio.txt)")
    return faltando


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pdf", type=Path, default=PDF_PADRAO)
    ap.add_argument("--saida", type=Path, default=SAIDA_PADRAO)
    args = ap.parse_args()

    paginas = ler_paginas(args.pdf)
    corpo, notas = separar_rodapes(paginas)
    sumario = ler_sumario(corpo)
    unidades, anomalias = analisar(corpo, sumario)

    extras = (
        [p["titulo"] for p in sumario]
        + [c["titulo"] for p in sumario for c in p["capitulos"]]
        + [s["titulo"] for p in sumario for c in p["capitulos"] for s in c["secoes"]]
        + [n["texto"] for n in notas]
    )
    corrigir, trocas = corrigir_artefatos(unidades, extras)
    for p in sumario:
        p["titulo"] = corrigir(p["titulo"])
        for c in p["capitulos"]:
            c["titulo"] = corrigir(c["titulo"])
            for s in c["secoes"]:
                s["titulo"] = corrigir(s["titulo"])
    for u in unidades:
        if u.secao:
            u.secao = corrigir(u.secao)
    for n in notas:
        n["texto"] = corrigir(n["texto"])

    faltando = escrever(args.saida, args.pdf, sumario, unidades, notas, anomalias, trocas)
    return 1 if faltando else 0


if __name__ == "__main__":
    sys.exit(main())
