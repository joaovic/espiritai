#!/usr/bin/env python3
"""Testes unitários e de integração do roteiro canônico e pipeline de áudio (UT-003 a UT-007, IT-004)."""

from __future__ import annotations

import array
import copy
import json
import math
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from video import gerar_audio  # noqa: E402

# Os 6 novos IDs N1 formalizados em paralelo no slice S1 (_spec.md).
# Em S2 (branch slice/sinfonia-s2 antes do merge de S1), apenas estes 6 IDs
# podem ainda não existir em conhecimento/proposicoes/. Nos slices S4+/S6,
# todos estarão integrados e validar_roteiro(..., strict=True) deve passar sem avisos.
NOVOS_N1_CONTRATO_S1 = {
    "P-LE-0080-A",
    "P-LE-0178-A",
    "P-LE-0233-A",
    "P-AG-C06-0015-A",
    "P-AG-C11-0043-A",
    "P-ESE-C03-0019-A",
}


def _medir_wav(caminho: Path) -> tuple[int, int, int, float, float, int]:
    """Retorna (canais, sampwidth, samplerate, duracao_s, rms_norm, max_abs)."""
    with wave.open(str(caminho), "rb") as wf:
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        sr = wf.getframerate()
        frames = wf.getnframes()
        raw = wf.readframes(frames)
    pcm = array.array("h")
    pcm.frombytes(raw)
    if sys.byteorder != "little":
        pcm.byteswap()
    n = len(pcm)
    if n == 0:
        return ch, sw, sr, 0.0, 0.0, 0
    soma_q = 0.0
    max_abs = 0
    for s in pcm:
        a = -s if s < 0 else s
        if a > max_abs:
            max_abs = a
        x = s / 32768.0
        soma_q += x * x
    rms = math.sqrt(soma_q / n)
    return ch, sw, sr, frames / float(sr), rms, max_abs


class TestRoteiroCanoneEAudio(unittest.TestCase):
    def setUp(self) -> None:
        self.roteiro = gerar_audio.carregar_roteiro(gerar_audio.ROTEIRO_PADRAO)

    def test_ut003_estrutura_roteiro_canone(self) -> None:
        """UT-003: 270s, 7 atos contíguos, 8 escalas ordenadas e narração desligada por padrão."""
        self.assertEqual(self.roteiro["duracao_segundos"], 270)
        padroes = self.roteiro["padroes_ui"]
        self.assertTrue(padroes["rotulos_ativos"])
        self.assertIs(padroes["narracao_ativa"], False)
        self.assertEqual(padroes["filtro_referencias"], "completo")
        self.assertEqual(padroes["modo_camera"], "guiada")

        escalas = self.roteiro["escalas"]
        self.assertEqual(len(escalas), 8)
        logs = [e["log10_metros"] for e in escalas]
        self.assertEqual([e["indice"] for e in escalas], list(range(8)))
        self.assertEqual(logs, sorted(logs))
        self.assertEqual(len(set(logs)), 8)

        atos = self.roteiro["atos"]
        self.assertEqual(len(atos), 7)
        limites_esperados = [0, 40, 80, 130, 170, 205, 245, 270]
        for idx, ato in enumerate(atos):
            self.assertEqual(ato["id"], f"ATO_{idx + 1}")
            self.assertEqual(ato["ordem"], idx + 1)
            self.assertEqual(ato["inicio_s"], limites_esperados[idx])
            self.assertEqual(ato["fim_s"], limites_esperados[idx + 1])
            self.assertGreater(len(ato["referencias_n1"]), 0)
            self.assertIsInstance(ato["rotulos_cena"], list)
            self.assertGreater(len(ato["rotulos_cena"]), 0)
            self.assertGreater(len(ato["camera_keyframes"]), 0)
            self.assertIsInstance(ato["parametros_shader"], dict)

        # Ato VI deve marcar explicitamente a síntese cosmológica (M-CIENCIA)
        self.assertTrue(atos[5]["eh_sintese_cosmologica"])
        self.assertIn("Síntese Cosmológica", atos[5]["nota_epistemologica"])

        # Ato VI deve trazer o complemento de Laniakea e a precedência das escalas nas legendas
        complementares = "\n".join(atos[5].get("legendas_complementares") or [])
        self.assertIn("Laniakea é o superaglomerado de galáxias que abriga a Via Láctea", complementares)
        self.assertIn("100 mil galáxias", complementares)
        self.assertIn("520 milhões de anos-luz", complementares)
        self.assertIn(
            "Terra → Sistema Solar → Braço de Órion → Via Láctea → Grupo Local → "
            "Superaglomerado de Laniakea → Universo Observável",
            complementares,
        )

    def test_ut004_trava_anti_alucinacao_e_separacao_n1_n2(self) -> None:
        """UT-004: separa N1/N2 e rejeita IDs fictícios ou vazamentos de N2 em referencias_n1."""
        # Antes do merge de S1, apenas os 6 IDs de contrato S1 podem constar como pendentes.
        avisos = gerar_audio.validar_roteiro(self.roteiro, RAIZ, strict=False)
        prefixo = "Referência canônica inexistente na base EspiritAI: "
        ausentes = {a.removeprefix(prefixo) for a in avisos}
        self.assertTrue(
            ausentes.issubset(NOVOS_N1_CONTRATO_S1),
            f"IDs inesperados ausentes da base local: {sorted(ausentes - NOVOS_N1_CONTRATO_S1)}",
        )

        # Separação estrita N1 vs N2 em todos os 7 atos
        for ato in self.roteiro["atos"]:
            for ref in ato["referencias_n1"]:
                self.assertFalse(ref.startswith("ACL-"), f"{ato['id']} vazou {ref} em N1")
                self.assertFalse(ref.startswith("P-ACL-"), f"{ato['id']} vazou {ref} em N1")
                self.assertNotIn(
                    ref,
                    {"C-GOVERNADOR-PLANETARIO", "C-EXILIO-PLANETARIO", "T9", "T10", "T11"},
                    f"{ato['id']} vazou {ref} em N1",
                )

        # Injeção de ID fictício deve falhar deterministicamente no modo estrito
        copia_ficticio = copy.deepcopy(self.roteiro)
        for ato in copia_ficticio["atos"]:
            ato["referencias_n1"] = [r for r in ato["referencias_n1"] if r not in NOVOS_N1_CONTRATO_S1] or ["LE-q0001-2"]
        copia_ficticio["atos"][0]["referencias_n1"].insert(0, "LE-q9999-99")
        with self.assertRaises(ValueError) as ctx_fic:
            gerar_audio.validar_roteiro(copia_ficticio, RAIZ, strict=True)
        self.assertIn("LE-q9999-99", str(ctx_fic.exception))

        # Injeção de ID N2 (ACL-* ou T9) em referencias_n1 deve falhar sempre
        for vazamento in ("ACL-c03-s03-2", "P-ACL-C03-S02-A", "T9", "C-EXILIO-PLANETARIO"):
            copia_n2 = copy.deepcopy(self.roteiro)
            copia_n2["atos"][2]["referencias_n1"].append(vazamento)
            with self.assertRaises(ValueError) as ctx_n2:
                gerar_audio.validar_roteiro(copia_n2, RAIZ, strict=False)
            self.assertIn(vazamento, str(ctx_n2.exception))

    def test_ut005_sintetizar_trilha_orquestral_curta(self) -> None:
        """UT-005: amostra de 6.0s gera WAV estéreo 48 kHz válido, audível e sem clipping."""
        with tempfile.TemporaryDirectory() as tmp:
            wav_path = Path(tmp) / "amostra.wav"
            gerar_audio.sintetizar_trilha_orquestral(wav_path, duracao_segundos=6.0, sample_rate=48000)
            self.assertTrue(wav_path.is_file())
            ch, sw, sr, dur, rms, max_abs = _medir_wav(wav_path)
            self.assertEqual(ch, 2)
            self.assertEqual(sw, 2)
            self.assertEqual(sr, 48000)
            self.assertAlmostEqual(dur, 6.0, delta=0.05)
            self.assertGreater(rms, 0.01)
            self.assertLessEqual(max_abs, 32760)

    def test_ut006_narracao_ducking_e_legendas_srt(self) -> None:
        """UT-006: trilha narrada com ducking -7 dB e 3 variantes SRT com separação N1/N2."""
        with tempfile.TemporaryDirectory() as tmp:
            dir_tmp = Path(tmp)
            esq, dir_ = gerar_audio.sintetizar_buffers_orquestrais(duracao_segundos=6.0, sample_rate=48000)
            orq_wav = dir_tmp / "trilha_orquestral.wav"
            gerar_audio._escrever_wav_atomico(orq_wav, esq, dir_, sample_rate=48000)

            nar_wav = dir_tmp / "trilha_narrada.wav"
            cues_json = dir_tmp / "narracao_cues.json"
            modo_tts, cues = gerar_audio.sintetizar_trilha_narrada(
                roteiro=self.roteiro,
                orquestral_esq=esq,
                orquestral_dir=dir_,
                caminho_wav=nar_wav,
                caminho_cues=cues_json,
                duracao_segundos=6.0,
                sample_rate=48000,
            )
            self.assertTrue(modo_tts)
            self.assertEqual(len(cues), 7)
            ch, sw, sr, dur, rms, max_abs = _medir_wav(nar_wav)
            self.assertEqual((ch, sw, sr), (2, 2, 48000))
            self.assertAlmostEqual(dur, 6.0, delta=0.05)
            self.assertGreater(rms, 0.01)
            self.assertLessEqual(max_abs, 32760)
            self.assertNotEqual(orq_wav.read_bytes(), nar_wav.read_bytes())

            cues_data = json.loads(cues_json.read_text(encoding="utf-8"))
            self.assertEqual(cues_data["ducking_db"], -7.0)
            self.assertEqual(cues_data["narracao_sintetizador"], modo_tts)

            srts = gerar_audio.exportar_legendas_srt(self.roteiro, dir_tmp)
            poetica = srts["legendas_poetica_srt"].read_text(encoding="utf-8")
            n1 = srts["legendas_n1_srt"].read_text(encoding="utf-8")
            completa = srts["legendas_completa_srt"].read_text(encoding="utf-8")

            self.assertIn("00:00:00,000 --> 00:00:40,000", poetica)
            self.assertIn("00:04:05,000 --> 00:04:30,000", poetica)

            # legendas_n1.srt NÃO pode conter referências exclusivas de Nível 2
            for proibido in ("ACL-", "P-ACL-", "C-GOVERNADOR-PLANETARIO", "C-EXILIO-PLANETARIO", "T9", "T10", "T11"):
                self.assertNotIn(proibido, n1)
            self.assertIn("P-AG-C11-0043-A", n1)

            # legendas_completa.srt deve incluir N1, N2 e nota de síntese cosmológica sem duplicação
            self.assertIn("N1:", completa)
            self.assertIn("N2:", completa)
            self.assertIn("ACL-c03-s03-2", completa)
            self.assertIn("T9", completa)
            self.assertIn("Síntese Cosmológica", completa)
            self.assertNotIn("Síntese Cosmológica (M-CIENCIA): Síntese Cosmológica", completa)
            # Ato VI: complemento de Laniakea e proporção das escalas nas três variantes
            for srt in (poetica, n1, completa):
                self.assertIn(
                    "Laniakea é o superaglomerado de galáxias que abriga a Via Láctea",
                    srt,
                )
                self.assertIn(
                    "Terra → Sistema Solar → Braço de Órion → Via Láctea → Grupo Local → "
                    "Superaglomerado de Laniakea → Universo Observável",
                    srt,
                )

            # Verifica ortografia corrigida do Ato V (REV-007)
            self.assertNotIn("Inperdível", completa)
            self.assertIn("Imperdível", completa)

    def test_ut007_cli_duracao_invalida(self) -> None:
        """UT-007: --duracao -5 --json deve sair com código 2 e {"ok": false, "erro": ...}."""
        proc = subprocess.run(
            [sys.executable, str(RAIZ / "video" / "gerar_audio.py"), "--duracao", "-5", "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 2)
        payload = json.loads(proc.stdout)
        self.assertIs(payload.get("ok"), False)
        self.assertIn("erro", payload)
        self.assertTrue(payload["erro"])

    def test_it004_cli_geracao_completa_curta(self) -> None:
        """IT-004: CLI gera WAV orquestral, M4A e 3 SRTs (narração desligada por padrão)."""
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [
                    sys.executable,
                    str(RAIZ / "video" / "gerar_audio.py"),
                    "--duracao",
                    "10",
                    "--saida",
                    tmp,
                    "--permitir-refs-pendentes",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
            payload = json.loads(proc.stdout)
            self.assertIs(payload.get("ok"), True)
            self.assertEqual(payload.get("sample_rate"), 48000)
            self.assertAlmostEqual(payload.get("duracao_segundos"), 10.0, delta=0.01)
            self.assertIs(payload.get("narracao_habilitada"), False)
            self.assertIn("trilha_orquestral_wav", payload["arquivos"])
            for chave in ("trilha_narrada_wav", "trilha_narrada_m4a", "narracao_tempos_json"):
                self.assertNotIn(chave, payload["arquivos"])
            for chave, caminho_str in payload["arquivos"].items():
                caminho = Path(caminho_str)
                self.assertTrue(caminho.is_file(), f"Ausente: {chave} -> {caminho}")
                self.assertGreater(caminho.stat().st_size, 0, f"Vazio: {chave}")


if __name__ == "__main__":
    unittest.main()
