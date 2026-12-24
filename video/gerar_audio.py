#!/usr/bin/env python3
"""Validador de roteiro canônico e gerador de áudio/legendas do EspiritAI (Cosmos 3D).

Produz de forma determinística e 100% original (licença CC0-1.0, sem amostras de terceiros):
- build/video/trilha_orquestral.wav   (48 kHz, 16-bit PCM estéreo, Ré Lídio / Ré Maior)
- build/video/trilha_orquestral.m4a   (AAC 192 kbps via ffmpeg)
- build/video/legendas_poetica.srt    (legendas contemplativas poéticas)
- build/video/legendas_n1.srt         (estudo estrito Nível 1 / Kardec — sem ACL/T9–T11)
- build/video/legendas_completa.srt   (estudo completo N1 + N2 + síntese cosmológica)

Narração pt-BR (temporariamente desabilitada — aguardando voz de melhor qualidade):
- Use `--com-narracao` para gerar `trilha_narrada.wav`, `trilha_narrada.m4a` e
  `narracao_cues.json` (mixagem com ducking suave -7 dB via `libespeak-ng`).
"""

from __future__ import annotations

import argparse
import array
import ctypes
import glob
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from itertools import repeat
from operator import add, mul
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parent.parent
ROTEIRO_PADRAO = RAIZ / "video" / "roteiro_canone.json"
SAIDA_PADRAO = RAIZ / "build" / "video"

SAMPLE_RATE = 48000
CHANNELS = 2
SAMPLE_WIDTH = 2  # 16-bit PCM
DURACAO_MIN = 5.0
DURACAO_MAX = 600.0
DUCKING_DB = -7.0
DUCKING_GAIN = 10.0 ** (DUCKING_DB / 20.0)  # ~0.4467
PEAK_LIMIT_DBFS = -1.0
MAX_INT16 = 32767
PEAK_LIMIT_LIN = 10.0 ** (PEAK_LIMIT_DBFS / 20.0)  # ~0.89125
LICENCA_AUDIO = "CC0-1.0 / Dominio Publico (sintese procedural original sem amostras de terceiros)"

EXCLUIR_CONHECIMENTO = {"index.md", "log.md", "regras.md", "README.md"}

# IDs exclusivos de Nível 2 / derivados condicionais proibidos em referencias_n1
IDS_N2_PROIBIDOS_EM_N1 = {
    "C-GOVERNADOR-PLANETARIO",
    "C-EXILIO-PLANETARIO",
    "T9",
    "T10",
    "T11",
}
PREFIXOS_N2_PROIBIDOS_EM_N1 = ("ACL-", "P-ACL-")

# Frequências base (A4 = 440 Hz; tônica Ré3 = 146.83 Hz)
NOTAS_HZ: dict[str, float] = {
    "D2": 73.42,
    "E2": 82.41,
    "F#2": 92.50,
    "G2": 98.00,
    "G#2": 103.83,
    "A2": 110.00,
    "B2": 123.47,
    "C#3": 138.59,
    "D3": 146.83,
    "E3": 164.81,
    "F#3": 185.00,
    "G3": 196.00,
    "G#3": 207.65,
    "A3": 220.00,
    "B3": 246.94,
    "C#4": 277.18,
    "D4": 293.66,
    "E4": 329.63,
    "F#4": 369.99,
    "G4": 392.00,
    "G#4": 415.30,
    "A4": 440.00,
    "B4": 493.88,
    "C#5": 554.37,
    "D5": 587.33,
    "E5": 659.25,
    "F#5": 739.99,
    "G5": 783.99,
    "G#5": 830.61,
    "A5": 880.00,
    "B5": 987.77,
    "D6": 1174.66,
}

# Partitura original em 7 movimentos (cobertura exata 0..270s, Ré Lídio / Ré Maior)
# Cada entrada: (inicio_s, fim_s, acordes[(peso, notas)], pad_gain, str_gain, horn_notas, arp_densidade)
MOVIMENTOS_PARTITURA: list[dict[str, Any]] = [
    {
        "id": "ATO_1",
        "inicio": 0.0,
        "fim": 40.0,
        "pad_gain": 0.42,
        "str_gain": 0.14,
        "horn_gain": 0.0,
        "brilho_harp": 0.16,
        "arp_intervalo": 2.4,
        "acordes": [
            (0.0, 14.0, ["D2", "A2", "E3", "F#3", "A3", "D4"]),        # Dadd9 aberto
            (14.0, 27.0, ["D2", "A2", "G#3", "A3", "E4"]),             # D Lídio luminoso
            (27.0, 40.0, ["A2", "E3", "A3", "B3", "F#4"]),             # A6sus
        ],
        "melodia_trompa": [],
        "notas_harpa": ["D5", "E5", "F#5", "A5", "G#5", "E5", "A4", "D5"],
    },
    {
        "id": "ATO_2",
        "inicio": 40.0,
        "fim": 80.0,
        "pad_gain": 0.36,
        "str_gain": 0.28,
        "horn_gain": 0.0,
        "brilho_harp": 0.22,
        "arp_intervalo": 1.35,
        "acordes": [
            (40.0, 50.0, ["D2", "A2", "D3", "F#3", "A3", "D4"]),       # D
            (50.0, 60.0, ["G2", "D3", "G3", "B3", "F#4"]),             # Gmaj7
            (60.0, 70.0, ["B2", "F#3", "A3", "D4", "F#4"]),            # Bm7
            (70.0, 80.0, ["A2", "E3", "A3", "B3", "E4"]),              # Aadd9
        ],
        "melodia_trompa": [],
        "notas_harpa": ["D5", "F#5", "A5", "D6", "B4", "F#5", "E5", "A5"],
    },
    {
        "id": "ATO_3",
        "inicio": 80.0,
        "fim": 130.0,
        # 80..110s: Si menor expressivo (exílio de Capela) -> 110..130s: Ré Maior luminoso (acolhimento)
        "pad_gain": 0.34,
        "str_gain": 0.34,
        "horn_gain": 0.14,
        "brilho_harp": 0.20,
        "arp_intervalo": 1.55,
        "acordes": [
            (80.0, 90.0, ["B2", "F#3", "B3", "D4", "F#4"]),            # Bm
            (90.0, 100.0, ["G2", "D3", "B3", "D4", "F#4"]),            # Gmaj7
            (100.0, 110.0, ["E2", "B2", "E3", "G3", "B3", "D4"]),      # Em7 -> preparo
            (110.0, 120.0, ["D2", "A2", "D3", "F#3", "C#4", "E4"]),    # Dmaj9 acolhimento
            (120.0, 130.0, ["G2", "D3", "B3", "D4", "A4"]),            # Gmaj9 -> luz
        ],
        "melodia_trompa": [
            (110.5, 115.5, "F#4"),
            (115.5, 119.5, "A4"),
            (119.5, 124.5, "B4"),
            (124.5, 129.5, "A4"),
        ],
        "notas_harpa": ["F#4", "B4", "D5", "F#5", "G4", "D5", "F#5", "A5", "D5", "E5"],
    },
    {
        "id": "ATO_4",
        "inicio": 130.0,
        "fim": 170.0,
        "pad_gain": 0.34,
        "str_gain": 0.30,
        "horn_gain": 0.10,
        "brilho_harp": 0.25,
        "arp_intervalo": 1.05,
        "acordes": [
            (130.0, 140.0, ["G2", "D3", "B3", "C#4", "F#4"]),          # G Lídio
            (140.0, 150.0, ["F#2", "D3", "A3", "D4", "F#4"]),          # D/F#
            (150.0, 160.0, ["E2", "B2", "G3", "D4", "F#4"]),           # Em9
            (160.0, 170.0, ["A2", "E3", "A3", "D4", "G4"]),            # A11
        ],
        "melodia_trompa": [
            (134.0, 141.0, "G4"),
            (141.0, 149.0, "F#4"),
            (152.0, 159.0, "E4"),
            (159.0, 168.0, "A4"),
        ],
        "notas_harpa": ["G5", "F#5", "D5", "B4", "A5", "G5", "E5", "D5"],
    },
    {
        "id": "ATO_5",
        "inicio": 170.0,
        "fim": 205.0,
        "pad_gain": 0.38,
        "str_gain": 0.36,
        "horn_gain": 0.22,
        "brilho_harp": 0.23,
        "arp_intervalo": 1.15,
        "acordes": [
            (170.0, 180.0, ["D2", "A2", "D3", "F#3", "A3", "E4"]),     # Dadd9
            (180.0, 189.0, ["C#3", "E3", "A3", "E4", "A4"]),           # A/C#
            (189.0, 197.0, ["B2", "F#3", "D4", "F#4", "A4"]),          # Bm7
            (197.0, 205.0, ["G2", "D3", "B3", "D4", "G4", "A4"]),      # G6/9
        ],
        "melodia_trompa": [
            (171.0, 177.0, "D4"),
            (177.0, 183.0, "E4"),
            (183.0, 189.0, "F#4"),
            (189.0, 197.0, "A4"),
            (197.0, 204.5, "B4"),
        ],
        "notas_harpa": ["D5", "A5", "F#5", "D6", "E5", "A5", "B5", "A5"],
    },
    {
        "id": "ATO_6",
        "inicio": 205.0,
        "fim": 245.0,
        "pad_gain": 0.42,
        "str_gain": 0.40,
        "horn_gain": 0.26,
        "brilho_harp": 0.26,
        "arp_intervalo": 0.95,
        "acordes": [
            (205.0, 215.0, ["D2", "A2", "D3", "F#3", "G#3", "E4"]),    # D Lídio amplo
            (215.0, 225.0, ["A2", "E3", "A3", "C#4", "E4", "A4"]),     # A maior nobre
            (225.0, 235.0, ["B2", "F#3", "B3", "D4", "F#4", "A4"]),    # Bm7
            (235.0, 245.0, ["G2", "D3", "G3", "B3", "F#4", "A4"]),     # Gmaj9
        ],
        "melodia_trompa": [
            (206.0, 214.0, "A4"),
            (214.0, 222.0, "C#5"),
            (222.0, 232.0, "D5"),
            (232.0, 244.0, "B4"),
        ],
        "notas_harpa": ["A5", "D6", "F#5", "G#5", "E5", "B5", "A5", "D5"],
    },
    {
        "id": "ATO_7",
        "inicio": 245.0,
        "fim": 270.0,
        "pad_gain": 0.44,
        "str_gain": 0.34,
        "horn_gain": 0.24,
        "brilho_harp": 0.20,
        "arp_intervalo": 1.65,
        "acordes": [
            (245.0, 255.0, ["D2", "A2", "D3", "F#3", "B3", "E4"]),     # D6/9
            (255.0, 270.0, ["D2", "A2", "D3", "F#3", "A3", "D4"]),     # D luminoso final
        ],
        "melodia_trompa": [
            (245.5, 252.0, "A4"),
            (252.0, 260.0, "F#4"),
            (260.0, 267.5, "D4"),
        ],
        "notas_harpa": ["D5", "F#5", "A5", "D6", "A5", "F#5", "D5"],
    },
]

_TWO_PI = 2.0 * math.pi


def _eh_id_n2_proibido_em_n1(ref_id: str) -> bool:
    if ref_id in IDS_N2_PROIBIDOS_EM_N1:
        return True
    return ref_id.startswith(PREFIXOS_N2_PROIBIDOS_EM_N1)


def carregar_roteiro(caminho: Path | str = ROTEIRO_PADRAO) -> dict[str, Any]:
    with open(caminho, encoding="utf-8") as fh:
        return json.load(fh)


def _carregar_ids_base(base_dir: Path) -> tuple[set[str], dict[str, int]]:
    """Carrega todos os bloco_id/unit_id de fontes/ e nos (com nível) de conhecimento/."""
    todos_ids: set[str] = set()
    niveis_nos: dict[str, int] = {}

    fontes_dir = base_dir / "fontes"
    if fontes_dir.is_dir():
        for obra_dir in sorted(fontes_dir.iterdir()):
            if not obra_dir.is_dir():
                continue
            for jsonl in sorted(obra_dir.glob("*.jsonl")):
                if jsonl.name == "textos.jsonl":
                    continue
                with open(jsonl, encoding="utf-8") as fh:
                    for linha in fh:
                        linha = linha.strip()
                        if not linha:
                            continue
                        try:
                            obj = json.loads(linha)
                        except json.JSONDecodeError:
                            continue
                        uid = obj.get("id")
                        if isinstance(uid, str):
                            todos_ids.add(uid)
                        for blk in obj.get("blocos") or ():
                            bid = blk.get("id")
                            if isinstance(bid, str):
                                todos_ids.add(bid)

    conhec_dir = base_dir / "conhecimento"
    if conhec_dir.is_dir():
        for md in sorted(conhec_dir.rglob("*.md")):
            if md.name in EXCLUIR_CONHECIMENTO:
                continue
            node_id = md.stem
            todos_ids.add(node_id)
            texto = md.read_text(encoding="utf-8")
            nivel_no = 1
            m_auth = re.search(r"^nivel_autoridade:\s*(\d+)", texto, re.M)
            m_niv = re.search(r"^\s*nivel:\s*(\d+)", texto, re.M)
            if m_auth:
                nivel_no = int(m_auth.group(1))
            elif m_niv:
                nivel_no = int(m_niv.group(1))
            elif _eh_id_n2_proibido_em_n1(node_id):
                nivel_no = 2
            niveis_nos[node_id] = nivel_no

    return todos_ids, niveis_nos


def validar_roteiro(
    roteiro: dict[str, Any],
    base_dir: Path | str = RAIZ,
    strict: bool = True,
) -> list[str]:
    """Valida estrutura, contiguidade, separação N1/N2 e existência canônica dos IDs.

    Retorna lista de avisos (vazia quando tudo existe). Em modo `strict=True`, lança
    ValueError determinístico ao encontrar qualquer referência inexistente.
    """
    avisos: list[str] = []
    if not isinstance(roteiro, dict):
        raise ValueError("Roteiro deve ser um objeto JSON.")

    duracao = roteiro.get("duracao_segundos")
    if not isinstance(duracao, (int, float)) or duracao <= 0:
        raise ValueError("Campo duracao_segundos inválido no roteiro.")

    padroes = roteiro.get("padroes_ui")
    if not isinstance(padroes, dict):
        raise ValueError("Campo padroes_ui ausente no roteiro.")
    if not isinstance(padroes.get("narracao_ativa"), bool):
        raise ValueError("padroes_ui.narracao_ativa deve ser booleano.")

    escalas = roteiro.get("escalas")
    if not isinstance(escalas, list) or len(escalas) != 8:
        raise ValueError("O roteiro deve declarar exatamente 8 escalas astronômicas.")
    log_anterior = -math.inf
    for idx, esc in enumerate(escalas):
        if esc.get("indice") != idx:
            raise ValueError(f"Escala fora de ordem no índice {idx}.")
        lm = esc.get("log10_metros")
        if not isinstance(lm, (int, float)) or lm <= log_anterior:
            raise ValueError(f"log10_metros não está estritamente crescente na escala {idx}.")
        log_anterior = float(lm)

    atos = roteiro.get("atos")
    if not isinstance(atos, list) or len(atos) != 7:
        raise ValueError("O roteiro deve conter exatamente 7 atos.")

    t_esperado = 0.0
    todos_refs: list[tuple[str, str, str]] = []
    for idx, ato in enumerate(atos):
        ato_id = ato.get("id")
        if ato_id != f"ATO_{idx + 1}" or ato.get("ordem") != idx + 1:
            raise ValueError(f"Ato inválido na posição {idx}: {ato_id}")
        ini = float(ato.get("inicio_s", -1))
        fim = float(ato.get("fim_s", -1))
        if abs(ini - t_esperado) > 1e-6 or fim <= ini:
            raise ValueError(
                f"Descontinuidade temporal em {ato_id}: esperado inicio_s={t_esperado}, "
                f"obtido [{ini}, {fim}]."
            )
        t_esperado = fim

        esc_idx = ato.get("escala_indice")
        if not isinstance(esc_idx, int) or not (0 <= esc_idx < len(escalas)):
            raise ValueError(f"escala_indice inválido em {ato_id}: {esc_idx}")

        refs_n1 = ato.get("referencias_n1")
        refs_n2 = ato.get("referencias_n2")
        if not isinstance(refs_n1, list) or len(refs_n1) == 0:
            raise ValueError(f"{ato_id} deve possuir ao menos uma referência em referencias_n1.")
        if not isinstance(refs_n2, list):
            raise ValueError(f"{ato_id} deve possuir lista referencias_n2.")

        for ref in refs_n1:
            if not isinstance(ref, str) or not ref.strip():
                raise ValueError(f"Referência N1 vazia em {ato_id}.")
            if _eh_id_n2_proibido_em_n1(ref):
                raise ValueError(
                    f"Violação epistemológica (M-HIERARQUIA): ID de Nível 2 '{ref}' "
                    f"não pode aparecer em referencias_n1 de {ato_id}."
                )
            todos_refs.append((ato_id, "referencias_n1", ref))

        for ref in refs_n2:
            if not isinstance(ref, str) or not ref.strip():
                raise ValueError(f"Referência N2 vazia em {ato_id}.")
            todos_refs.append((ato_id, "referencias_n2", ref))

        for campo in ("titulo", "legenda_poetica", "narracao_ptbr", "nota_epistemologica"):
            if not isinstance(ato.get(campo), str) or not ato[campo].strip():
                raise ValueError(f"Campo obrigatório '{campo}' vazio em {ato_id}.")

        complementares = ato.get("legendas_complementares")
        if complementares is not None:
            if not isinstance(complementares, list) or not all(
                isinstance(linha, str) and linha.strip() for linha in complementares
            ):
                raise ValueError(
                    f"Campo 'legendas_complementares' deve ser lista de textos não vazios em {ato_id}."
                )

    if abs(t_esperado - float(duracao)) > 1e-6:
        raise ValueError(
            f"Os atos terminam em {t_esperado}s, mas duracao_segundos={duracao}s."
        )

    base = Path(base_dir)
    todos_ids, niveis_nos = _carregar_ids_base(base)
    if todos_ids:
        ausentes_vistos: set[str] = set()
        for ato_id, grupo, ref in todos_refs:
            if ref in niveis_nos and grupo == "referencias_n1" and niveis_nos[ref] != 1:
                raise ValueError(
                    f"Violação epistemológica (M-HIERARQUIA): nó '{ref}' tem nível "
                    f"{niveis_nos[ref]} e não pode estar em referencias_n1 de {ato_id}."
                )
            if ref not in todos_ids:
                msg = f"Referência canônica inexistente na base EspiritAI: {ref}"
                if strict:
                    raise ValueError(msg)
                if ref not in ausentes_vistos:
                    ausentes_vistos.add(ref)
                    avisos.append(msg)
    elif strict:
        raise ValueError(f"Base de fontes/conhecimento não encontrada em: {base}")

    return avisos


def _somar_no_buffer(destino: array.array, inicio: int, trecho: array.array, ganho: float = 1.0) -> None:
    """Adiciona `trecho * ganho` em `destino[inicio:]` usando map() em C."""
    n_dest = len(destino)
    if inicio >= n_dest:
        return
    n = min(len(trecho), n_dest - inicio)
    if n <= 0:
        return
    fatia_dest = destino[inicio : inicio + n]
    if ganho == 1.0:
        destino[inicio : inicio + n] = array.array("f", map(add, fatia_dest, trecho[:n]))
    else:
        escalado = map(mul, trecho[:n], repeat(ganho, n))
        destino[inicio : inicio + n] = array.array("f", map(add, fatia_dest, escalado))


def _envelope_suave(n: int, ataque: int, release: int) -> array.array:
    """Envelope cosseno (ataque e decaimento suaves, sem cliques)."""
    ataque = max(1, min(ataque, n // 2))
    release = max(1, min(release, n // 2))
    env = [1.0] * n
    for i in range(ataque):
        env[i] = 0.5 * (1.0 - math.cos(math.pi * i / ataque))
    start_rel = n - release
    for i in range(release):
        env[start_rel + i] = 0.5 * (1.0 + math.cos(math.pi * i / release))
    return array.array("f", env)


def _ciclo_base_harmonico(
    freq_hz: float,
    harmonicos: list[tuple[float, float]],
    sample_rate: int = SAMPLE_RATE,
    fase_inicial: float = 0.0,
) -> array.array:
    """Pré-calcula um bloco periódico contínuo curto (~0.25s) para tiling rápido."""
    ciclos = max(1, round(freq_hz * 0.25))
    n_ciclo = max(32, int(round(ciclos * sample_rate / freq_hz)))
    w_base = _TWO_PI * ciclos / n_ciclo
    ciclo = [0.0] * n_ciclo
    c_sin = math.sin
    for ordem, amp in harmonicos:
        if amp == 0.0:
            continue
        w = w_base * ordem
        for i in range(n_ciclo):
            ciclo[i] += amp * c_sin(w * i + fase_inicial)
    return array.array("f", ciclo)


def _tile_ciclo(ciclo: array.array, n_total: int) -> array.array:
    n_ciclo = len(ciclo)
    repeticoes = (n_total // n_ciclo) + 1
    return (ciclo * repeticoes)[:n_total]


def _ciclo_harmonico_tile(
    freq_hz: float,
    harmonicos: list[tuple[float, float]],
    duracao_s: float,
    sample_rate: int = SAMPLE_RATE,
    fase_inicial: float = 0.0,
) -> array.array:
    """Gera uma onda periódica suave rapidamente via ciclo curto + repetição em C."""
    n_total = max(1, int(round(duracao_s * sample_rate)))
    ciclo = _ciclo_base_harmonico(freq_hz, harmonicos, sample_rate, fase_inicial)
    return _tile_ciclo(ciclo, n_total)


def _sintetizar_nota_harpa(freq_hz: float, duracao_s: float = 2.6, sample_rate: int = SAMPLE_RATE) -> array.array:
    """Harpa/piano cristalino por decaimento harmônico múltiplo (som doce e sem aspereza)."""
    n = max(1, int(round(duracao_s * sample_rate)))
    # Gera apenas ~1.8s ou duracao_s; plucks são esparsos e muito rápidos em Python
    ataque = max(1, int(0.008 * sample_rate))
    w1 = _TWO_PI * freq_hz / sample_rate
    # Taxas de decaimento diferenciadas por harmônico
    d1 = math.exp(-2.1 / sample_rate)
    d2 = math.exp(-3.4 / sample_rate)
    d3 = math.exp(-5.0 / sample_rate)
    d4 = math.exp(-6.8 / sample_rate)
    e1, e2, e3, e4 = 1.0, 0.42, 0.16, 0.06
    c_sin = math.sin
    out = [0.0] * n
    for i in range(n):
        ph = w1 * i
        s = (
            e1 * c_sin(ph)
            + e2 * c_sin(ph * 2.0)
            + e3 * c_sin(ph * 3.0)
            + e4 * c_sin(ph * 4.006)
        )
        if i < ataque:
            s *= i / ataque
        out[i] = s * 0.42
        e1 *= d1
        e2 *= d2
        e3 *= d3
        e4 *= d4
    return array.array("f", out)


def _sintetizar_trompa(freq_hz: float, duracao_s: float, sample_rate: int = SAMPLE_RATE) -> array.array:
    """Trompa nobre quente e arredondada para os Atos III (resolução) e V–VII."""
    n = max(1, int(round(duracao_s * sample_rate)))
    harmonicos = [(1.0, 0.62), (2.0, 0.34), (3.0, 0.18), (4.0, 0.09), (5.0, 0.04)]
    onda = _ciclo_harmonico_tile(freq_hz, harmonicos, duracao_s, sample_rate)
    env = _envelope_suave(n, int(min(0.65 * sample_rate, n * 0.28)), int(min(0.95 * sample_rate, n * 0.32)))
    return array.array("f", map(mul, onda, env))


def _aplicar_reverb_estereo(esq: array.array, dir_: array.array, sample_rate: int = SAMPLE_RATE) -> None:
    """Aplica reverberação catedralícia estéreo multi-tap (~3.1s de cauda) em C via map()."""
    n = len(esq)
    # 8 taps primos/decorrelacionados entre L e R para espacialização ampla sem ressonância metálica
    taps = [
        (0.047, 0.25, 0.12),
        (0.113, 0.12, 0.24),
        (0.239, 0.20, 0.14),
        (0.419, 0.14, 0.18),
        (0.733, 0.14, 0.10),
        (1.259, 0.10, 0.12),
        (2.011, 0.065, 0.08),
        (3.109, 0.04, 0.05),
    ]
    base_l = array.array("f", esq)
    base_r = array.array("f", dir_)
    for atraso_s, g_ll, g_lr in taps:
        d = int(atraso_s * sample_rate)
        if d >= n:
            continue
        m = n - d
        esq[d:] = array.array("f", map(add, esq[d:], map(mul, base_l[:m], repeat(g_ll, m))))
        esq[d:] = array.array("f", map(add, esq[d:], map(mul, base_r[:m], repeat(g_lr, m))))
        dir_[d:] = array.array("f", map(add, dir_[d:], map(mul, base_r[:m], repeat(g_ll, m))))
        dir_[d:] = array.array("f", map(add, dir_[d:], map(mul, base_l[:m], repeat(g_lr, m))))


def _normalizar_e_limitar_tanh(esq: array.array, dir_: array.array) -> tuple[array.array, array.array]:
    """Aplica limitador suave tanh e garante pico <= -1.0 dBFS."""
    n = len(esq)
    max_raw = max(max(esq, default=0.0), abs(min(esq, default=0.0)), max(dir_, default=0.0), abs(min(dir_, default=0.0)))
    if max_raw < 1e-6:
        return esq, dir_
    # Drive moderado para colagem orquestral quente sem saturação dura
    drive = 1.15 / max(max_raw, 1e-6)
    norm_tanh = math.tanh(1.15)
    escala = PEAK_LIMIT_LIN / norm_tanh

    c_tanh = math.tanh
    out_l = array.array("f", (c_tanh(x * drive) * escala for x in esq))
    out_r = array.array("f", (c_tanh(x * drive) * escala for x in dir_))
    return out_l, out_r


def _intercalar_int16(esq: array.array, dir_: array.array) -> bytes:
    """Converte dois buffers float32 [-1, 1] em bytes PCM 16-bit estéreo intercalados."""
    n = len(esq)
    inter = array.array("h", [0]) * (2 * n)
    lim = int(MAX_INT16 * PEAK_LIMIT_LIN)
    # Limita estritamente para evitar qualquer clipping
    def _q(x: float) -> int:
        v = int(x * MAX_INT16)
        if v > lim:
            return lim
        if v < -lim:
            return -lim
        return v

    inter[0::2] = array.array("h", (_q(x) for x in esq))
    inter[1::2] = array.array("h", (_q(x) for x in dir_))
    if sys.byteorder != "little":
        inter.byteswap()
    return inter.tobytes()


def _escrever_wav_atomico(caminho: Path, esq: array.array, dir_: array.array, sample_rate: int = SAMPLE_RATE) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    tmp = caminho.with_suffix(caminho.suffix + ".part")
    pcm = _intercalar_int16(esq, dir_)
    try:
        with wave.open(str(tmp), "wb") as wf:
            wf.setnchannels(CHANNELS)
            wf.setsampwidth(SAMPLE_WIDTH)
            wf.setframerate(sample_rate)
            wf.writeframes(pcm)
        os.replace(tmp, caminho)
    except Exception:
        if tmp.exists():
            tmp.unlink(missing_ok=True)
        raise


def _escrever_texto_atomico(caminho: Path, conteudo: str) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    tmp = caminho.with_suffix(caminho.suffix + ".part")
    try:
        tmp.write_text(conteudo, encoding="utf-8")
        os.replace(tmp, caminho)
    except Exception:
        if tmp.exists():
            tmp.unlink(missing_ok=True)
        raise


def sintetizar_buffers_orquestrais(
    duracao_segundos: float = 270.0,
    sample_rate: int = SAMPLE_RATE,
) -> tuple[array.array, array.array]:
    """Sintetiza a trilha orquestral/espacial original em 7 movimentos (float32 L/R)."""
    if duracao_segundos <= 0:
        raise ValueError("duracao_segundos deve ser positiva.")

    n_total = max(1, int(round(duracao_segundos * sample_rate)))
    esq = array.array("f", repeat(0.0, n_total))
    dir_ = array.array("f", repeat(0.0, n_total))
    escala_t = duracao_segundos / 270.0

    # Harmonias: pad coral com formantes vocálicos suaves ("Ahhh") e cordas sinfônicas
    harm_coral = [(1.0, 0.56), (2.0, 0.24), (3.0, 0.14), (4.0, 0.11), (5.0, 0.05)]
    harm_cordas = [(1.0, 0.50), (2.0, 0.28), (3.0, 0.17), (4.0, 0.09), (5.0, 0.05), (6.0, 0.025)]

    cache_harpa: dict[str, array.array] = {}
    cache_ciclos: dict[tuple[str, str], array.array] = {}

    def _get_ciclo(nota: str, tag: str, freq_hz: float, harmonicos: list[tuple[float, float]], fase: float) -> array.array:
        chave = (nota, tag)
        ciclo = cache_ciclos.get(chave)
        if ciclo is None:
            ciclo = _ciclo_base_harmonico(freq_hz, harmonicos, sample_rate, fase_inicial=fase)
            cache_ciclos[chave] = ciclo
        return ciclo

    for mov in MOVIMENTOS_PARTITURA:
        pad_g = mov["pad_gain"]
        str_g = mov["str_gain"]
        horn_g = mov["horn_gain"]
        brilho_h = mov["brilho_harp"]

        for ini_ref, fim_ref, notas in mov["acordes"]:
            ini_s = ini_ref * escala_t
            fim_s = fim_ref * escala_t
            # Pequeno overlap (1.8s escalado) para transição legatíssimo sem buracos
            overlap_s = min(1.8 * escala_t, (fim_s - ini_s) * 0.35)
            ini_idx = max(0, int(round(ini_s * sample_rate)))
            fim_idx = min(n_total, int(round((fim_s + overlap_s) * sample_rate)))
            n_seg = fim_idx - ini_idx
            if n_seg <= 64:
                continue
            ataque = max(16, int(min(1.35 * escala_t * sample_rate, n_seg * 0.38)))
            release = max(16, int(min(1.85 * escala_t * sample_rate, n_seg * 0.42)))
            env = _envelope_suave(n_seg, ataque, release)

            acorde_l = array.array("f", repeat(0.0, n_seg))
            acorde_r = array.array("f", repeat(0.0, n_seg))
            peso_nota = 1.0 / max(2.2, len(notas) ** 0.72)
            for idx_n, nota in enumerate(notas):
                f = NOTAS_HZ[nota]
                pan = 0.22 + 0.56 * (idx_n / max(1, len(notas) - 1))
                gl = math.cos(pan * math.pi * 0.5)
                gr = math.sin(pan * math.pi * 0.5)

                # Pad coral / espacial com ligeiro batimento estéreo
                p_l = _tile_ciclo(_get_ciclo(nota, "pl", f * 0.9988, harm_coral, 0.3), n_seg)
                p_r = _tile_ciclo(_get_ciclo(nota, "pr", f * 1.0012, harm_coral, 1.1), n_seg)
                amp_pad = pad_g * peso_nota * 0.58
                _somar_no_buffer(acorde_l, 0, p_l, amp_pad * gl)
                _somar_no_buffer(acorde_r, 0, p_r, amp_pad * gr)

                # Cordas ensemble
                if str_g > 0.0:
                    s_l = _tile_ciclo(_get_ciclo(nota, "sl", f * 1.0020, harm_cordas, 1.7), n_seg)
                    s_r = _tile_ciclo(_get_ciclo(nota, "sr", f * 0.9979, harm_cordas, 2.3), n_seg)
                    amp_str = str_g * peso_nota * 0.52
                    _somar_no_buffer(acorde_l, 0, s_l, amp_str * gr)
                    _somar_no_buffer(acorde_r, 0, s_r, amp_str * gl)

            # Aplica envelope uma única vez por acorde antes de somar no master
            _somar_no_buffer(esq, ini_idx, array.array("f", map(mul, acorde_l, env)))
            _somar_no_buffer(dir_, ini_idx, array.array("f", map(mul, acorde_r, env)))

        # Trompa nobre (Atos III resolução e V–VII)
        if horn_g > 0.0:
            for h_ini, h_fim, h_nota in mov["melodia_trompa"]:
                ini_s = h_ini * escala_t
                fim_s = h_fim * escala_t
                dur_h = max(0.35, fim_s - ini_s)
                if ini_s >= duracao_segundos:
                    continue
                buf_h = _sintetizar_trompa(NOTAS_HZ[h_nota], min(dur_h, duracao_segundos - ini_s), sample_rate)
                idx_h = int(round(ini_s * sample_rate))
                _somar_no_buffer(esq, idx_h, buf_h, horn_g * 0.50)
                _somar_no_buffer(dir_, idx_h, buf_h, horn_g * 0.44)

        # Harpa / piano cristalino (arpejos suaves distribuídos no campo estéreo)
        notas_h = mov["notas_harpa"]
        passo_s = max(0.28, mov["arp_intervalo"] * max(0.35, escala_t))
        t_cur = mov["inicio"] * escala_t + 0.15 * max(0.35, escala_t)
        t_lim = mov["fim"] * escala_t - 0.15 * max(0.35, escala_t)
        idx_arp = 0
        while t_cur < t_lim and t_cur < duracao_segundos - 0.08:
            nome = notas_h[idx_arp % len(notas_h)]
            if nome not in cache_harpa:
                cache_harpa[nome] = _sintetizar_nota_harpa(NOTAS_HZ[nome], min(2.4, max(0.6, duracao_segundos * 0.45)), sample_rate)
            pluck = cache_harpa[nome]
            pos = int(round(t_cur * sample_rate))
            pan_h = 0.18 + 0.64 * ((idx_arp % 5) / 4.0)
            gl_h = math.cos(pan_h * math.pi * 0.5) * brilho_h
            gr_h = math.sin(pan_h * math.pi * 0.5) * brilho_h
            _somar_no_buffer(esq, pos, pluck, gl_h)
            _somar_no_buffer(dir_, pos, pluck, gr_h)
            t_cur += passo_s
            idx_arp += 1

    # Reverberação catedralícia estéreo (~3.1s de cauda)
    _aplicar_reverb_estereo(esq, dir_, sample_rate)

    # Fade-in e fade-out globais suaves
    fade_in = max(16, int(min(1.4, duracao_segundos * 0.15) * sample_rate))
    fade_out = max(16, int(min(2.4, duracao_segundos * 0.20) * sample_rate))
    env_global = _envelope_suave(n_total, fade_in, fade_out)
    esq = array.array("f", map(mul, esq, env_global))
    dir_ = array.array("f", map(mul, dir_, env_global))

    return _normalizar_e_limitar_tanh(esq, dir_)


def sintetizar_trilha_orquestral(
    caminho_saida: Path | str,
    duracao_segundos: float = 270.0,
    sample_rate: int = SAMPLE_RATE,
) -> Path:
    """Gera arquivo WAV estéreo 48 kHz 16-bit da trilha orquestral/espacial original."""
    saida = Path(caminho_saida)
    esq, dir_ = sintetizar_buffers_orquestrais(duracao_segundos=duracao_segundos, sample_rate=sample_rate)
    _escrever_wav_atomico(saida, esq, dir_, sample_rate=sample_rate)
    return saida


def _reamostrar_linear(amostras: array.array, sr_orig: int, sr_dest: int) -> array.array:
    """Reamostragem linear simples para áudio de voz mono."""
    if sr_orig == sr_dest or len(amostras) <= 1:
        return amostras
    n_orig = len(amostras)
    n_dest = max(1, int(round(n_orig * sr_dest / sr_orig)))
    razao = (n_orig - 1) / max(1, n_dest - 1)
    out = [0.0] * n_dest
    for i in range(n_dest):
        pos = i * razao
        j = int(pos)
        frac = pos - j
        if j + 1 < n_orig:
            out[i] = amostras[j] * (1.0 - frac) + amostras[j + 1] * frac
        else:
            out[i] = amostras[j]
    return array.array("f", out)


def _suavizar_voz_lowpass(amostras: array.array, alpha: float = 0.28) -> array.array:
    """Filtro passa-baixa de 1 polo para deixar a síntese vocal mais suave e serena."""
    y = 0.0
    out = [0.0] * len(amostras)
    uma_menos = 1.0 - alpha
    for i, x in enumerate(amostras):
        y = alpha * x + uma_menos * y
        out[i] = y
    return array.array("f", out)


def _encontrar_libespeak_ng() -> str | None:
    candidatos = [
        "/usr/lib/x86_64-linux-gnu/libespeak-ng.so.1",
        "/usr/lib/aarch64-linux-gnu/libespeak-ng.so.1",
    ]
    for c in candidatos:
        if os.path.exists(c):
            return c
    matches = glob.glob("/usr/lib/*/libespeak-ng.so*")
    return matches[0] if matches else None


def _sintetizar_fala_espeak_cli(texto: str, bin_espeak: str, sample_rate: int = SAMPLE_RATE) -> array.array:
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        tmp_wav = Path(tf.name)
    try:
        proc = subprocess.run(
            [bin_espeak, "-v", "pt-br", "-s", "138", "-p", "42", "-w", str(tmp_wav), texto],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0 or not tmp_wav.is_file() or tmp_wav.stat().st_size <= 44:
            return array.array("f")
        with wave.open(str(tmp_wav), "rb") as wf:
            sr_orig = wf.getframerate()
            raw = wf.readframes(wf.getnframes())
        pcm = array.array("h")
        pcm.frombytes(raw)
        if sys.byteorder != "little":
            pcm.byteswap()
        mono = array.array("f", (s / 32768.0 for s in pcm))
        return _suavizar_voz_lowpass(_reamostrar_linear(mono, sr_orig, sample_rate))
    finally:
        tmp_wav.unlink(missing_ok=True)


def _sintetizar_fala_libespeak(texto: str, lib_path: str, sample_rate: int = SAMPLE_RATE) -> array.array:
    """Sintetiza pt-BR via libespeak-ng.so.1 (ctypes stdlib, sem daemon de áudio)."""
    lib = ctypes.CDLL(lib_path)
    cb_type = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_short), ctypes.c_int, ctypes.c_void_p)
    buf = bytearray()

    def _cb(wav_ptr: Any, num_samples: int, _events: Any) -> int:
        if wav_ptr and num_samples > 0:
            buf.extend(ctypes.string_at(wav_ptr, num_samples * 2))
        return 0

    c_cb = cb_type(_cb)
    lib.espeak_Initialize.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
    lib.espeak_Initialize.restype = ctypes.c_int
    sr_orig = int(lib.espeak_Initialize(2, 500, None, 0))  # AUDIO_OUTPUT_SYNCHRONOUS = 2
    if sr_orig <= 0:
        return array.array("f")
    try:
        lib.espeak_SetSynthCallback.argtypes = [cb_type]
        lib.espeak_SetSynthCallback(c_cb)
        lib.espeak_SetVoiceByName.argtypes = [ctypes.c_char_p]
        lib.espeak_SetVoiceByName(b"pt-br")
        lib.espeak_SetParameter.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int]
        lib.espeak_SetParameter(1, 138, 0)  # espeakRATE
        lib.espeak_SetParameter(3, 42, 0)   # espeakPITCH
        lib.espeak_SetParameter(4, 34, 0)   # espeakRANGE
        dados = texto.encode("utf-8")
        lib.espeak_Synth.argtypes = [
            ctypes.c_char_p,
            ctypes.c_size_t,
            ctypes.c_uint,
            ctypes.c_int,
            ctypes.c_uint,
            ctypes.c_uint,
            ctypes.POINTER(ctypes.c_uint),
            ctypes.c_void_p,
        ]
        lib.espeak_Synth(dados, len(dados) + 1, 0, 0, 0, 1, None, None)  # espeakCHARS_UTF8 = 1
        lib.espeak_Synchronize()
    finally:
        lib.espeak_Terminate()

    if not buf:
        return array.array("f")
    pcm = array.array("h")
    pcm.frombytes(buf)
    if sys.byteorder != "little":
        pcm.byteswap()
    mono = array.array("f", (s / 32768.0 for s in pcm))
    return _suavizar_voz_lowpass(_reamostrar_linear(mono, sr_orig, sample_rate))


def _sintetizar_chime_ato(ordem: int, duracao_s: float = 1.8, sample_rate: int = SAMPLE_RATE) -> array.array:
    """Fallback harmônico contemplativo quando nenhum sintetizador TTS WAV está instalado."""
    notas_chime = ["D5", "F#5", "A5", "B5", "D6", "A5", "F#5"]
    freq = NOTAS_HZ[notas_chime[(ordem - 1) % len(notas_chime)]]
    return _sintetizar_nota_harpa(freq, duracao_s, sample_rate)


def detectar_sintetizador_narracao() -> tuple[str, str | None]:
    """Detecta o melhor sintetizador TTS WAV disponível no host."""
    espeak_bin = shutil.which("espeak-ng") or shutil.which("espeak")
    if espeak_bin:
        return "espeak-ng (pt-BR)", espeak_bin
    lib_espeak = _encontrar_libespeak_ng()
    if lib_espeak:
        return "libespeak-ng (pt-BR)", lib_espeak
    if shutil.which("spd-say"):
        return "chimes_fallback (spd-say detectado sem exportacao WAV; use Web Speech API no navegador)", None
    return "chimes_fallback (nenhum TTS WAV local instalado)", None


def _gerar_envelope_ducking(
    n_total: int,
    intervalos_fala: list[tuple[int, int]],
    sample_rate: int = SAMPLE_RATE,
) -> array.array:
    """Gera curva de ganho musical com atenuação suave de -7 dB durante cada fala."""
    env = array.array("f", repeat(1.0, n_total))
    atk = max(1, int(0.22 * sample_rate))
    rel = max(1, int(0.45 * sample_rate))
    queda = 1.0 - DUCKING_GAIN

    for ini, fim in intervalos_fala:
        i0 = max(0, min(ini, n_total))
        i1 = max(i0, min(fim, n_total))
        if i1 <= i0:
            continue
        r0 = max(0, i0 - atk)
        for i in range(r0, i0):
            prog = (i - r0) / max(1, i0 - r0)
            g = 1.0 - queda * (0.5 * (1.0 - math.cos(math.pi * prog)))
            if g < env[i]:
                env[i] = g
        for i in range(i0, i1):
            if DUCKING_GAIN < env[i]:
                env[i] = DUCKING_GAIN
        r1 = min(n_total, i1 + rel)
        for i in range(i1, r1):
            prog = (i - i1) / max(1, r1 - i1)
            g = DUCKING_GAIN + queda * (0.5 * (1.0 - math.cos(math.pi * prog)))
            if g < env[i]:
                env[i] = g
    return env


def sintetizar_trilha_narrada(
    roteiro: dict[str, Any],
    orquestral_esq: array.array,
    orquestral_dir: array.array,
    caminho_wav: Path | str,
    caminho_cues: Path | str,
    duracao_segundos: float = 270.0,
    sample_rate: int = SAMPLE_RATE,
) -> tuple[str, list[dict[str, Any]]]:
    """Gera trilha narrada pt-BR com ducking (-7 dB) e arquivo narracao_cues.json."""
    modo_tts, caminho_tts = detectar_sintetizador_narracao()
    n_total = len(orquestral_esq)
    voz_buf = array.array("f", repeat(0.0, n_total))
    escala_t = duracao_segundos / float(roteiro["duracao_segundos"])

    cues: list[dict[str, Any]] = []
    intervalos_fala: list[tuple[int, int]] = []

    for ato in roteiro["atos"]:
        ini_ato = float(ato["inicio_s"]) * escala_t
        fim_ato = float(ato["fim_s"]) * escala_t
        janela_s = fim_ato - ini_ato
        # Em amostras muito curtas (<15s), só narra o início para manter fala inteligível
        if duracao_segundos < 15.0 and ato["ordem"] > 1:
            cues.append({
                "ato_id": ato["id"],
                "ordem": ato["ordem"],
                "inicio_s": round(ini_ato, 3),
                "fim_s": round(fim_ato, 3),
                "fala_inicio_s": None,
                "fala_fim_s": None,
                "texto": ato["narracao_ptbr"],
                "modo": modo_tts,
            })
            continue

        atraso_fala = min(1.8 * escala_t, 1.8) if duracao_segundos >= 15.0 else 0.4
        inicio_fala_s = ini_ato + atraso_fala
        max_fala_s = max(0.5, (fim_ato - inicio_fala_s) - (0.35 if duracao_segundos >= 15.0 else 0.25))

        amostras_fala = array.array("f")
        if caminho_tts and modo_tts.startswith("espeak-ng"):
            amostras_fala = _sintetizar_fala_espeak_cli(ato["narracao_ptbr"], caminho_tts, sample_rate)
        elif caminho_tts and modo_tts.startswith("libespeak-ng"):
            amostras_fala = _sintetizar_fala_libespeak(ato["narracao_ptbr"], caminho_tts, sample_rate)
        else:
            amostras_fala = _sintetizar_chime_ato(int(ato["ordem"]), min(1.8, max_fala_s), sample_rate)

        if not amostras_fala:
            amostras_fala = _sintetizar_chime_ato(int(ato["ordem"]), min(1.8, max_fala_s), sample_rate)
            modo_efetivo = "chimes_fallback (erro na sintese TTS local)"
        else:
            modo_efetivo = modo_tts

        max_samples = min(len(amostras_fala), int(round(max_fala_s * sample_rate)))
        if max_samples <= 0:
            continue
        trecho = amostras_fala[:max_samples]
        fade_f = min(int(0.18 * sample_rate), len(trecho) // 3)
        env_f = _envelope_suave(len(trecho), min(int(0.06 * sample_rate), len(trecho) // 4), max(1, fade_f))
        trecho = array.array("f", map(mul, trecho, env_f))

        pico_f = max(max(trecho, default=0.0), abs(min(trecho, default=0.0)))
        ganho_f = (0.78 / pico_f) if pico_f > 1e-5 else 0.0
        pos_ini = int(round(inicio_fala_s * sample_rate))
        _somar_no_buffer(voz_buf, pos_ini, trecho, ganho_f)

        pos_fim = min(n_total, pos_ini + len(trecho))
        intervalos_fala.append((pos_ini, pos_fim))
        cues.append({
            "ato_id": ato["id"],
            "ordem": ato["ordem"],
            "inicio_s": round(ini_ato, 3),
            "fim_s": round(fim_ato, 3),
            "fala_inicio_s": round(pos_ini / sample_rate, 3),
            "fala_fim_s": round(pos_fim / sample_rate, 3),
            "texto": ato["narracao_ptbr"],
            "modo": modo_efetivo,
        })

    duck_env = _gerar_envelope_ducking(n_total, intervalos_fala, sample_rate)
    mix_l = array.array("f", map(add, map(mul, orquestral_esq, duck_env), voz_buf))
    mix_r = array.array("f", map(add, map(mul, orquestral_dir, duck_env), voz_buf))
    mix_l, mix_r = _normalizar_e_limitar_tanh(mix_l, mix_r)

    _escrever_wav_atomico(Path(caminho_wav), mix_l, mix_r, sample_rate=sample_rate)
    payload_cues = {
        "duracao_segundos": round(duracao_segundos, 3),
        "sample_rate": sample_rate,
        "ducking_db": DUCKING_DB,
        "narracao_sintetizador": modo_tts,
        "licenca": LICENCA_AUDIO,
        "cues": cues,
    }
    _escrever_texto_atomico(Path(caminho_cues), json.dumps(payload_cues, ensure_ascii=False, indent=2) + "\n")
    return modo_tts, cues


def _formatar_tempo_srt(segundos: float) -> str:
    ms_total = max(0, int(round(segundos * 1000.0)))
    horas = ms_total // 3_600_000
    resto = ms_total % 3_600_000
    minutos = resto // 60_000
    resto = resto % 60_000
    segs = resto // 1000
    ms = resto % 1000
    return f"{horas:02d}:{minutos:02d}:{segs:02d},{ms:03d}"


def exportar_legendas_srt(
    roteiro: dict[str, Any],
    dir_saida: Path | str,
    duracao_segundos: float | None = None,
) -> dict[str, Path]:
    """Exporta as 3 variantes .srt (poética, estudo N1 e estudo completo N1+N2+cosmologia)."""
    saida = Path(dir_saida)
    duracao_base = float(roteiro["duracao_segundos"])
    duracao_alvo = duracao_base if duracao_segundos is None else float(duracao_segundos)
    escala_t = duracao_alvo / duracao_base

    blocos_poetica: list[str] = []
    blocos_n1: list[str] = []
    blocos_completa: list[str] = []

    for idx, ato in enumerate(roteiro["atos"], start=1):
        t_ini = _formatar_tempo_srt(float(ato["inicio_s"]) * escala_t)
        t_fim = _formatar_tempo_srt(float(ato["fim_s"]) * escala_t)
        cab = f"{idx}\n{t_ini} --> {t_fim}"
        titulo = f"Ato {ato['ordem']} — {ato['titulo']}"
        poetica = ato["legenda_poetica"]
        complementares = [
            linha.strip()
            for linha in (ato.get("legendas_complementares") or [])
            if isinstance(linha, str) and linha.strip()
        ]

        refs_n1 = [r for r in ato["referencias_n1"] if not _eh_id_n2_proibido_em_n1(r)]
        refs_n2 = list(ato.get("referencias_n2") or [])

        blocos_poetica.append(f"{cab}\n" + "\n".join([titulo, poetica, *complementares]) + "\n")

        linha_n1 = f"Nível 1 (Kardec): {', '.join(refs_n1)}"
        blocos_n1.append(f"{cab}\n" + "\n".join([titulo, poetica, *complementares, linha_n1]) + "\n")

        linhas_comp = [titulo, poetica, *complementares, f"N1: {', '.join(refs_n1)}"]
        if refs_n2:
            linhas_comp.append(f"N2: {', '.join(refs_n2)}")
        if ato.get("eh_sintese_cosmologica"):
            nota = ato["nota_epistemologica"]
            if nota.startswith("Síntese Cosmológica"):
                linhas_comp.append(nota)
            else:
                linhas_comp.append(f"Síntese Cosmológica (M-CIENCIA): {nota}")
        else:
            linhas_comp.append(ato["nota_epistemologica"])
        blocos_completa.append(f"{cab}\n" + "\n".join(linhas_comp) + "\n")

    arquivos = {
        "legendas_poetica_srt": saida / "legendas_poetica.srt",
        "legendas_n1_srt": saida / "legendas_n1.srt",
        "legendas_completa_srt": saida / "legendas_completa.srt",
    }
    _escrever_texto_atomico(arquivos["legendas_poetica_srt"], "\n".join(blocos_poetica))
    _escrever_texto_atomico(arquivos["legendas_n1_srt"], "\n".join(blocos_n1))
    _escrever_texto_atomico(arquivos["legendas_completa_srt"], "\n".join(blocos_completa))
    return arquivos


def converter_wav_para_m4a(wav_path: Path, m4a_path: Path) -> None:
    """Converte WAV para M4A (AAC 192 kbps) com escrita atômica via ffmpeg."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg não encontrado no PATH.")
    tmp = m4a_path.with_suffix(".part.m4a")
    try:
        proc = subprocess.run(
            [
                ffmpeg,
                "-y",
                "-v",
                "error",
                "-i",
                str(wav_path),
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                str(tmp),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg falhou ao gerar {m4a_path.name}: {proc.stderr.strip()}")
        os.replace(tmp, m4a_path)
    except Exception:
        if tmp.exists():
            tmp.unlink(missing_ok=True)
        raise


def gerar_todos_artefatos(
    dir_saida: Path | str = SAIDA_PADRAO,
    duracao_segundos: float = 270.0,
    caminho_roteiro: Path | str = ROTEIRO_PADRAO,
    strict_refs: bool = True,
    com_narracao: bool = False,
) -> tuple[dict[str, Any], list[str]]:
    """Executa validação, síntese orquestral, AAC/M4A e SRTs (narração opcional via `com_narracao`)."""
    roteiro = carregar_roteiro(caminho_roteiro)
    avisos = validar_roteiro(roteiro, base_dir=RAIZ, strict=strict_refs)

    saida = Path(dir_saida)
    saida.mkdir(parents=True, exist_ok=True)

    orq_wav = saida / "trilha_orquestral.wav"
    orq_m4a = saida / "trilha_orquestral.m4a"

    esq, dir_ = sintetizar_buffers_orquestrais(duracao_segundos=duracao_segundos, sample_rate=SAMPLE_RATE)
    _escrever_wav_atomico(orq_wav, esq, dir_, sample_rate=SAMPLE_RATE)
    converter_wav_para_m4a(orq_wav, orq_m4a)

    arquivos = {
        "trilha_orquestral_wav": str(orq_wav),
        "trilha_orquestral_m4a": str(orq_m4a),
    }
    modo_tts: str | None = None
    if com_narracao:
        nar_wav = saida / "trilha_narrada.wav"
        nar_m4a = saida / "trilha_narrada.m4a"
        cues_json = saida / "narracao_cues.json"
        modo_tts, _cues = sintetizar_trilha_narrada(
            roteiro=roteiro,
            orquestral_esq=esq,
            orquestral_dir=dir_,
            caminho_wav=nar_wav,
            caminho_cues=cues_json,
            duracao_segundos=duracao_segundos,
            sample_rate=SAMPLE_RATE,
        )
        converter_wav_para_m4a(nar_wav, nar_m4a)
        arquivos.update({
            "trilha_narrada_wav": str(nar_wav),
            "trilha_narrada_m4a": str(nar_m4a),
            "narracao_tempos_json": str(cues_json),
        })

    srts = exportar_legendas_srt(roteiro, saida, duracao_segundos=duracao_segundos)
    arquivos.update({
        "legendas_poetica_srt": str(srts["legendas_poetica_srt"]),
        "legendas_n1_srt": str(srts["legendas_n1_srt"]),
        "legendas_completa_srt": str(srts["legendas_completa_srt"]),
    })

    resultado = {
        "ok": True,
        "duracao_segundos": float(duracao_segundos),
        "sample_rate": SAMPLE_RATE,
        "narracao_habilitada": bool(com_narracao),
        "arquivos": arquivos,
        "licenca": LICENCA_AUDIO,
    }
    if com_narracao and modo_tts:
        resultado["narracao_sintetizador"] = modo_tts
    if avisos:
        resultado["avisos"] = avisos
    return resultado, avisos


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Gera trilha orquestral/espacial e legendas do Cosmos 3D.")
    parser.add_argument("--saida", default="build/video", help="Diretório de saída dos artefatos.")
    parser.add_argument("--duracao", type=float, default=270.0, help="Duração em segundos (5 a 600).")
    parser.add_argument("--roteiro", default=str(ROTEIRO_PADRAO), help="Caminho para roteiro_canone.json.")
    parser.add_argument("--json", action="store_true", help="Emite saída estruturada JSON em stdout.")
    parser.add_argument(
        "--com-narracao",
        action="store_true",
        help="Gera também a narração pt-BR experimental (desabilitada por padrão aguardando voz melhor).",
    )
    parser.add_argument(
        "--permitir-refs-pendentes",
        action="store_true",
        help="Emite avisos em vez de abortar caso referências ainda não estejam integradas na base local.",
    )
    args = parser.parse_args(argv)

    if not math.isfinite(args.duracao) or args.duracao < DURACAO_MIN or args.duracao > DURACAO_MAX:
        erro = "A duração deve ser um número positivo entre 5 e 600 segundos."
        if args.json:
            print(json.dumps({"ok": False, "erro": erro}, ensure_ascii=False))
        else:
            print(f"[audio] ERRO: {erro}", file=sys.stderr)
        return 2

    try:
        resultado, avisos = gerar_todos_artefatos(
            dir_saida=args.saida,
            duracao_segundos=args.duracao,
            caminho_roteiro=args.roteiro,
            strict_refs=not args.permitir_refs_pendentes,
            com_narracao=args.com_narracao,
        )
    except ValueError as exc:
        if args.json:
            print(json.dumps({"ok": False, "erro": str(exc)}, ensure_ascii=False))
        else:
            print(f"[audio] ERRO: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        if args.json:
            print(json.dumps({"ok": False, "erro": str(exc)}, ensure_ascii=False))
        else:
            print(f"[audio] ERRO: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    else:
        for aviso in avisos:
            print(f"[audio] AVISO: {aviso}", file=sys.stderr)
        print(f"[audio] Roteiro validado: 7 atos, {args.duracao:.1f}s")
        print(f"[audio] Trilha orquestral/espacial gerada: {resultado['arquivos']['trilha_orquestral_wav']} (48000 Hz, estéreo)")
        if args.com_narracao:
            print(f"[audio] Faixa com narração pt-BR gerada: {resultado['arquivos']['trilha_narrada_wav']} ({resultado['narracao_sintetizador']})")
            print(
                "[audio] Versões web compactadas (AAC/M4A): "
                f"{resultado['arquivos']['trilha_orquestral_m4a']}, {resultado['arquivos']['trilha_narrada_m4a']}"
            )
        else:
            print("[audio] Narração pt-BR desabilitada por padrão (use --com-narracao para gerar experimentalmente).")
            print(f"[audio] Versão web compactada (AAC/M4A): {resultado['arquivos']['trilha_orquestral_m4a']}")
        print(
            "[audio] Legendas geradas: "
            f"{resultado['arquivos']['legendas_poetica_srt']}, "
            f"{resultado['arquivos']['legendas_n1_srt']}, "
            f"{resultado['arquivos']['legendas_completa_srt']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
