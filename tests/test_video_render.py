import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agentes.ceo import ceo
from agentes.conteudo import gestor_publicacao
from tools import video_render
from tools.video_prep import preparar_storyboard


class FakeHTTPResponse:
    def __init__(self, estado):
        self.estado = estado

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def getcode(self):
        return self.estado


class VideoRenderTest(unittest.TestCase):
    def _guiao(self):
        guiao = {
            "id": "2026-12-09",
            "data": "2026-12-09",
            "estado": "aprovado",
            "com_afiliado": False,
            "titulo": "Pequenas ideias para o teu T1",
            "linhas": [
                "O Mikey olha para a sala.",
                "Uma ideia simples pode ajudar.",
                "Escolhe o que funciona para ti.",
                "Segue para mais ideias de T1.",
            ],
            "legenda": "Conteúdo criado com ajuda de IA.",
        }
        guiao["storyboard"] = preparar_storyboard(guiao)
        return guiao

    def _preparar_memoria(self, raiz, guiao=None):
        memoria = raiz / "memoria"
        guioes = memoria / "guioes"
        guioes.mkdir(parents=True)
        ficheiro = guioes / "2026-12-09.json"
        ficheiro.write_text(
            json.dumps(guiao or self._guiao(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return memoria, ficheiro

    def test_renderiza_mp4_com_mocks_e_associa_url_sem_mudar_texto(self):
        with tempfile.TemporaryDirectory() as nome:
            raiz = Path(nome)
            memoria, ficheiro = self._preparar_memoria(raiz)
            video_dir = raiz / "site" / "videos"
            video_dir.mkdir(parents=True)
            antigo = video_dir / "antigo.mp4"
            antigo.write_bytes(b"old")
            os_mtime = time.time() - 4 * 24 * 60 * 60
            os.utime(antigo, (os_mtime, os_mtime))
            recente = video_dir / "recente.mp4"
            recente.write_bytes(b"recent")
            mtime_recente = time.time() - 2 * 24 * 60 * 60
            os.utime(recente, (mtime_recente, mtime_recente))

            vozes = []

            class FakeCommunicate:
                def __init__(self, texto, voice):
                    self.texto = texto
                    self.voice = voice
                    vozes.append(voice)

                async def save(self, destino):
                    Path(destino).write_bytes(b"fake-mp3")

            def desenhar(_dados, _batida, _indice, destino):
                Path(destino).write_bytes(b"fake-png")

            comandos = []

            def executar(comando, **_kwargs):
                comandos.append(comando)
                Path(comando[-1]).write_bytes(b"fake-mp4")
                return SimpleNamespace(returncode=0, stdout="", stderr="")

            with patch.object(video_render, "MEMORIA", memoria), patch.object(
                video_render, "VIDEO_DIR", video_dir
            ), patch.dict(
                "os.environ", {"SITE_BASE_URL": "https://example.github.io/vida-de-t1-"}
            ), patch.dict(
                sys.modules,
                {"edge_tts": SimpleNamespace(Communicate=FakeCommunicate)},
            ), patch.object(
                video_render, "_desenhar_cena", side_effect=desenhar
            ), patch.object(
                video_render.shutil, "which", return_value="ffmpeg"
            ), patch.object(
                video_render.subprocess, "run", side_effect=executar
            ):
                antes = json.loads(ficheiro.read_text(encoding="utf-8"))
                resultado = video_render.renderizar_video("guioes/2026-12-09.json")

            self.assertEqual(vozes, ["pt-PT-DuarteNeural"])
            self.assertTrue(Path(resultado["video"]).is_file())
            self.assertTrue(Path(resultado["legendas"]).is_file())
            self.assertEqual(
                resultado["url_video"],
                "https://example.github.io/vida-de-t1-/videos/2026-12-09.mp4",
            )
            depois = json.loads(ficheiro.read_text(encoding="utf-8"))
            antes["url_video"] = resultado["url_video"]
            self.assertEqual(depois, antes)
            self.assertFalse(antigo.exists())
            self.assertTrue(recente.exists())
            self.assertTrue(any("scale=1080:1920" in item for item in comandos[0]))
            self.assertTrue(any("atrim=0:30" in item for item in comandos[0]))

    def test_nao_renderiza_guiao_reprovado(self):
        with tempfile.TemporaryDirectory() as nome:
            memoria, _ = self._preparar_memoria(Path(nome), {
                **self._guiao(),
                "estado": "rejeitado",
            })
            with patch.object(video_render, "MEMORIA", memoria), patch.object(
                video_render, "_gerar_audio"
            ) as gerar_audio:
                with self.assertRaises(PermissionError):
                    video_render.renderizar_video("guioes/2026-12-09.json")
            gerar_audio.assert_not_called()

    def test_verifica_http_200_antes_de_chamar_buffer(self):
        with tempfile.TemporaryDirectory() as nome:
            _, ficheiro = self._preparar_memoria(Path(nome))
            guiao = json.loads(ficheiro.read_text(encoding="utf-8"))
            guiao["url_video"] = (
                "https://example.github.io/vida-de-t1-/videos/2026-12-09.mp4"
            )
            ficheiro.write_text(json.dumps(guiao), encoding="utf-8")
            resposta = FakeHTTPResponse(200)
            with patch.object(
                ceo,
                "_ficheiro_guiao_hoje",
                return_value=("2026-12-09", ficheiro),
            ), patch.dict(
                "os.environ", {"SITE_BASE_URL": "https://example.github.io/vida-de-t1-"}
            ), patch.object(
                ceo.urllib.request, "urlopen", return_value=resposta
            ) as urlopen, patch.object(
                gestor_publicacao,
                "listar_canais",
                return_value=[{
                    "id": "canal-1",
                    "rede": "instagram",
                    "desligado": False,
                    "bloqueado": False,
                }],
            ) as listar, patch.object(
                gestor_publicacao,
                "publicar",
                return_value={"estado": "PostActionSuccess"},
            ) as publicar, patch("builtins.print"):
                self.assertEqual(ceo.publicar(), 0)

            self.assertEqual(urlopen.call_args.args[0].method, "HEAD")
            listar.assert_called_once_with()
            publicar.assert_called_once_with("guioes/2026-12-09.json", "canal-1")

    def test_http_diferente_de_200_impede_chamada_ao_buffer(self):
        with tempfile.TemporaryDirectory() as nome:
            _, ficheiro = self._preparar_memoria(Path(nome))
            guiao = json.loads(ficheiro.read_text(encoding="utf-8"))
            guiao["url_video"] = (
                "https://example.github.io/vida-de-t1-/videos/2026-12-09.mp4"
            )
            ficheiro.write_text(json.dumps(guiao), encoding="utf-8")
            resposta = FakeHTTPResponse(404)
            with patch.object(
                ceo,
                "_ficheiro_guiao_hoje",
                return_value=("2026-12-09", ficheiro),
            ), patch.dict(
                "os.environ", {"SITE_BASE_URL": "https://example.github.io/vida-de-t1-"}
            ), patch.object(
                ceo.urllib.request, "urlopen", return_value=resposta
            ), patch.object(
                gestor_publicacao, "listar_canais"
            ) as listar, patch("builtins.print"):
                with self.assertRaisesRegex(RuntimeError, "HTTP 404"):
                    ceo.publicar()
            listar.assert_not_called()

    def test_falha_da_etapa_ceo_regista_licao_e_para(self):
        with patch.object(ceo, "gerar", side_effect=RuntimeError("ffmpeg indisponível")), patch(
            "tools.memoria.registar_licao"
        ) as registar, patch("builtins.print"):
            self.assertEqual(ceo.main(["--etapa", "gerar"]), 1)

        registar.assert_called_once_with(
            "Falha na etapa CEO gerar",
            "gerar",
            "Parou sem repetição automática",
            "ffmpeg indisponível",
        )


if __name__ == "__main__":
    unittest.main()
