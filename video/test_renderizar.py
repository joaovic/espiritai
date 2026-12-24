#!/usr/bin/env python3
"""Testes unitários e de integração do renderizador determinístico MP4 (UT-011, UT-012, IT-005)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from video import renderizar  # noqa: E402


class TestRenderizarUnit(unittest.TestCase):
    """UT-011 (Chromium ausente), UT-012 (escrita atômica), recorte SRT e validação CLI."""

    def test_ut011_chromium_env_invalido_codigo_3(self) -> None:
        """UT-011: ESPIRITAI_CHROMIUM_BIN inexistente retorna código 3 e CHROMIUM_NAO_ENCONTRADO."""
        env = dict(os.environ)
        env["ESPIRITAI_CHROMIUM_BIN"] = "/caminho/inexistente/chromium-nao-existe"
        proc = subprocess.run(
            [
                sys.executable,
                str(RAIZ / "video" / "renderizar.py"),
                "--preset",
                "preview",
                "--duracao",
                "4",
                "--json",
            ],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 3, msg=f"stdout={proc.stdout}\nstderr={proc.stderr}")
        payload = json.loads(proc.stdout)
        self.assertIs(payload.get("ok"), False)
        self.assertEqual(payload.get("codigo"), "CHROMIUM_NAO_ENCONTRADO")
        self.assertTrue(payload.get("erro"))

    def test_ut012_escrita_atomica_remove_part_em_falha_ffmpeg(self) -> None:
        """UT-012: falha simulada do ffmpeg remove .part.mp4 e não deixa arquivo final no destino."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            saida_final = tmp_dir / "atomico.mp4"
            part_esperado = renderizar._caminho_part(saida_final)

            # Simula um runner de pipeline cujo ffmpeg grava bytes parciais e retorna código != 0
            audio_dir = tmp_dir / "audio"
            audio_dir.mkdir()

            def _fake_ffmpeg_falha(**kwargs: object) -> dict[str, object]:
                ffmpeg_cmd = kwargs["ffmpeg_cmd"]
                assert isinstance(ffmpeg_cmd, list)
                destino_part = Path(ffmpeg_cmd[-1])
                destino_part.write_bytes(b"MP4-TRUNCADO-PARCIAL" * 100)
                raise RuntimeError("ffmpeg falhou com código 1: erro simulado")

            with self.assertRaises(RuntimeError) as ctx:
                renderizar.renderizar_video(
                    preset="preview",
                    duracao_s=4.0,
                    inicio_s=0.0,
                    saida=saida_final,
                    audio_dir=audio_dir,
                    chromium_bin="/bin/true",
                    ffmpeg_bin="/bin/true",
                    node_bin="/bin/true",
                    pipeline_fn=_fake_ffmpeg_falha,
                )
            self.assertIn("ffmpeg falhou", str(ctx.exception))
            self.assertFalse(part_esperado.exists(), ".part.mp4 deveria ter sido removido")
            self.assertFalse(saida_final.exists(), "arquivo final não deve existir após falha")

            # Também valida o encadeamento real de subprocessos quando ffmpeg sai com returncode != 0
            fake_node_bin = tmp_dir / "fake_node.sh"
            fake_ffmpeg = tmp_dir / "fake_ffmpeg.py"
            fake_node_bin.write_text(
                "#!/bin/sh\nprintf '\\377\\330\\377\\340fakejpeg'\nexit 0\n",
                encoding="utf-8",
            )
            fake_node_bin.chmod(0o755)
            fake_ffmpeg.write_text(
                "import pathlib, sys\n"
                "pathlib.Path(sys.argv[-1]).write_bytes(b'PARCIAL')\n"
                "sys.stderr.write('simulated ffmpeg error\\n')\n"
                "sys.exit(23)\n",
                encoding="utf-8",
            )
            part_sub = tmp_dir / "sub.part.mp4"
            with self.assertRaises(RuntimeError) as ctx2:
                renderizar._executar_pipeline_cdp_ffmpeg(
                    chromium_bin="/bin/true",
                    node_bin=str(fake_node_bin),
                    url_render="http://127.0.0.1:1/",
                    ffmpeg_cmd=[sys.executable, str(fake_ffmpeg), str(part_sub)],
                    width=1280,
                    height=720,
                    fps=30,
                    inicio_s=0.0,
                    total_frames=1,
                )
            self.assertIn("23", str(ctx2.exception))
            self.assertIn("simulated ffmpeg error", str(ctx2.exception))

    def test_recorte_srt_desloca_e_filtra_intervalo(self) -> None:
        """Recorte SRT desloca timestamps corretamente para janelas com inicio > 0."""
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "orig.srt"
            dst = Path(tmp) / "cut.srt"
            src.write_text(
                "1\n00:00:00,000 --> 00:00:40,000\nAto 1\n\n"
                "2\n00:00:40,000 --> 00:01:20,000\nAto 2\n\n"
                "3\n00:01:20,000 --> 00:02:10,000\nAto 3\n",
                encoding="utf-8",
            )
            renderizar.recortar_srt(src, dst, inicio_s=75.0, duracao_s=15.0)
            texto = dst.read_text(encoding="utf-8")
            self.assertNotIn("Ato 1", texto)
            self.assertIn("00:00:00,000 --> 00:00:05,000\nAto 2", texto)
            self.assertIn("00:00:05,000 --> 00:00:15,000\nAto 3", texto)

    def test_cli_duracao_invalida_codigo_2(self) -> None:
        """--duracao negativa retorna código 2 e JSON estruturado."""
        proc = subprocess.run(
            [
                sys.executable,
                str(RAIZ / "video" / "renderizar.py"),
                "--preset",
                "preview",
                "--duracao",
                "-3",
                "--json",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 2, msg=f"stdout={proc.stdout}\nstderr={proc.stderr}")
        payload = json.loads(proc.stdout)
        self.assertIs(payload.get("ok"), False)
        self.assertIn("erro", payload)

    def test_cli_roteiro_inexistente_nao_reporta_chromium_ausente(self) -> None:
        """REV-005: --roteiro inexistente não deve retornar código 3 nem CHROMIUM_NAO_ENCONTRADO."""
        proc = subprocess.run(
            [
                sys.executable,
                str(RAIZ / "video" / "renderizar.py"),
                "--preset",
                "preview",
                "--roteiro",
                "/caminho/inexistente.json",
                "--json",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertIn(proc.returncode, (1, 2), msg=f"stdout={proc.stdout}\nstderr={proc.stderr}")
        payload = json.loads(proc.stdout)
        self.assertIs(payload.get("ok"), False)
        self.assertNotEqual(payload.get("codigo"), "CHROMIUM_NAO_ENCONTRADO")
        self.assertTrue(payload.get("erro"))


class TestRenderizarIntegration(unittest.TestCase):
    """IT-005: render real 4s preview (1280x720 @ 30fps) validado via ffprobe."""

    @classmethod
    def setUpClass(cls) -> None:
        chrome, _ = renderizar.descobrir_chromium()
        if not chrome:
            raise unittest.SkipTest("Chromium headless não encontrado")
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
            raise unittest.SkipTest("ffmpeg/ffprobe ausentes")
        if not (RAIZ / "build" / "espiritai.db").is_file():
            raise unittest.SkipTest("build/espiritai.db ausente; rode python3 ferramentas/compilar.py")

    def test_it005_render_real_preview_4s_ffprobe_6_streams(self) -> None:
        """IT-005: gera MP4 4s preview com WebGL2 real e valida os 6 streams no ffprobe (narração como default)."""
        with tempfile.TemporaryDirectory() as tmp:
            saida_mp4 = Path(tmp) / "teste.mp4"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(RAIZ / "video" / "renderizar.py"),
                    "--preset",
                    "preview",
                    "--duracao",
                    "4",
                    "--saida",
                    str(saida_mp4),
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=180,
            )
            self.assertEqual(
                proc.returncode,
                0,
                msg=f"stdout={proc.stdout}\nstderr={proc.stderr}",
            )
            payload = json.loads(proc.stdout)
            self.assertIs(payload.get("ok"), True)
            self.assertEqual(payload.get("preset"), "preview")
            self.assertEqual(payload.get("resolucao"), "1280x720")
            self.assertEqual(payload.get("fps"), 30)
            self.assertEqual(payload.get("quadros_renderizados"), 120)
            self.assertEqual(payload.get("backend"), "webgl2")
            self.assertTrue(saida_mp4.is_file())
            self.assertFalse(renderizar._caminho_part(saida_mp4).exists())

            probe = subprocess.run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_streams",
                    "-of",
                    "json",
                    str(saida_mp4),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            streams = json.loads(probe.stdout)["streams"]
            videos = [s for s in streams if s.get("codec_type") == "video"]
            audios = [s for s in streams if s.get("codec_type") == "audio"]
            subs = [s for s in streams if s.get("codec_type") == "subtitle"]

            self.assertEqual(len(videos), 1)
            self.assertEqual(videos[0].get("codec_name"), "h264")
            self.assertEqual(int(videos[0].get("width", 0)), 1280)
            self.assertEqual(int(videos[0].get("height", 0)), 720)
            self.assertEqual(int(videos[0].get("nb_frames", 0)), 120)
            self.assertEqual(videos[0].get("pix_fmt"), "yuv420p")

            self.assertEqual(len(audios), 2)
            self.assertEqual(audios[0].get("codec_name"), "aac")
            self.assertEqual(audios[1].get("codec_name"), "aac")
            self.assertEqual(int((audios[0].get("disposition") or {}).get("default", -1)), 1)
            self.assertEqual(int((audios[1].get("disposition") or {}).get("default", -1)), 0)

            self.assertEqual(len(subs), 3)
            for s in subs:
                self.assertEqual(s.get("codec_name"), "mov_text")
                self.assertEqual(int((s.get("disposition") or {}).get("default", -1)), 0)


if __name__ == "__main__":
    unittest.main()
