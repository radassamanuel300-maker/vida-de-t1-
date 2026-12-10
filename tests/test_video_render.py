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
from tests.conteudo_ficticio import LINHAS_LONGAS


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
    def _visuais_mock(self, pasta, criar_imagens=False):
        pasta = Path(pasta)
        pasta.mkdir(parents=True, exist_ok=True)
        visuais = []
        for indice in range(8):
            path = pasta / f"visual-{indice + 1}.jpg"
            if criar_imagens:
                from PIL import Image

                Image.new("RGB", (1080, 1920), (24 + indice, 28, 32)).save(path, format="JPEG")
            else:
                path.write_bytes(b"mock-image")
            visuais.append({"path": str(path), "kind": "image", "provider": "mock", "block": indice // 2})
        return visuais

    def _guiao(self):
        guiao = {
            "id": "2026-12-09",
            "data": "2026-12-09",
            "idioma": "pt-BR",
            "estado": "aprovado",
            "com_afiliado": False,
            "titulo": "Pequenas ideias para o teu T1",
            "linhas": LINHAS_LONGAS.copy(),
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
            legenda_antiga = video_dir / "recente.srt"
            legenda_antiga.write_text("old captions", encoding="utf-8")
            cena_antiga = video_dir / "recente-cena-1.jpg"
            cena_antiga.write_bytes(b"old scene")
            visuais = self._visuais_mock(raiz / "media")

            vozes = []

            class FakeCommunicate:
                def __init__(self, texto, voice, **kwargs):
                    self.texto = texto
                    self.voice = voice
                    vozes.append(voice)

                async def stream(self):
                    yield {"type": "audio", "data": b"fake-mp3"}
                    for indice, palavra in enumerate(self.texto.split()):
                        yield {"type": "WordBoundary", "offset": indice * 3_050_000, "duration": 1_500_000, "text": palavra}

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
                video_render.shutil, "which", return_value="ffmpeg"
            ), patch.object(
                video_render, "_duracao_ffprobe", return_value=47.0
            ), patch.object(
                video_render.subprocess, "run", side_effect=executar
            ):
                antes = json.loads(ficheiro.read_text(encoding="utf-8"))
                resultado = video_render.renderizar_video("guioes/2026-12-09.json", visuais)

            self.assertTrue(vozes)
            self.assertTrue(all(voz == "pt-BR-FranciscaNeural" for voz in vozes))
            self.assertTrue(Path(resultado["video"]).is_file())
            self.assertTrue(Path(resultado["legendas"]).is_file())
            self.assertGreaterEqual(resultado["segundos"], 50)
            self.assertLessEqual(resultado["segundos"], 55)
            self.assertEqual(
                resultado["url_video"],
                "https://example.github.io/vida-de-t1-/videos/2026-12-09.mp4",
            )
            depois = json.loads(ficheiro.read_text(encoding="utf-8"))
            antes["url_video"] = resultado["url_video"]
            self.assertEqual(depois["linhas"], antes["linhas"])
            self.assertEqual(depois["url_video"], resultado["url_video"])
            self.assertNotIn("clipes_pexels", depois)
            self.assertNotIn("visuais", depois)
            self.assertIn("legenda", depois)
            self.assertFalse(antigo.exists())
            self.assertFalse(recente.exists())
            self.assertFalse(legenda_antiga.exists())
            self.assertFalse(cena_antiga.exists())
            self.assertEqual({path.name for path in video_dir.iterdir()}, {"2026-12-09.mp4", "2026-12-09.srt"})
            filtro = comandos[0][comandos[0].index("-filter_complex") + 1]
            self.assertIn("scale=1080:1920", filtro)
            self.assertIn("concat=n=9", filtro)
            self.assertEqual(filtro.count("zoompan="), 8)
            self.assertIn("trim=duration=", filtro)
            self.assertIn("subtitles=", filtro)
            self.assertIn("-r", comandos[0])
            self.assertIn("24", comandos[0])
            self.assertEqual(comandos[0][comandos[0].index("-preset") + 1], "veryfast")
            self.assertEqual(comandos[0][comandos[0].index("-crf") + 1], "24")
            self.assertEqual(comandos[0][comandos[0].index("-threads") + 1], "2")

    def test_limpeza_mantem_apenas_video_atual_e_apaga_cenas_orfas(self):
        with tempfile.TemporaryDirectory() as nome:
            pasta = Path(nome)
            with patch.object(video_render, "VIDEO_DIR", pasta):
                for ficheiro in (
                    "ontem.mp4", "ontem.srt", "hoje.mp4", "hoje.srt",
                    "ontem-cena-1.jpg", "imagem-manual.png",
                ):
                    (pasta / ficheiro).write_bytes(b"asset")
                removidos = video_render._remover_mp4_antigos("hoje")
            self.assertEqual(set(removidos), {"ontem.mp4", "ontem.srt", "ontem-cena-1.jpg"})
            self.assertEqual(
                {path.name for path in pasta.iterdir()},
                {"hoje.mp4", "hoje.srt", "imagem-manual.png"},
            )

    def test_guiao_longo_real_desenha_todas_as_cenas_em_1080x1920(self):
        with tempfile.TemporaryDirectory() as nome:
            raiz = Path(nome)
            linhas = LINHAS_LONGAS.copy()
            guiao = {
                "id": "2026-12-09",
                "data": "2026-12-09",
                "idioma": "pt-BR",
                "estado": "aprovado",
                "com_afiliado": False,
                "titulo": "Como criar mais espaço visual numa casa pequena",
                "linhas": linhas,
                "legenda": "Dicas para uma casa pequena. Conteúdo criado com ajuda de IA.",
            }
            self.assertGreaterEqual(sum(len(l.split()) for l in linhas), 95)
            self.assertLessEqual(sum(len(l.split()) for l in linhas), 165)
            guiao["storyboard"] = preparar_storyboard(guiao)
            memoria, ficheiro = self._preparar_memoria(raiz, guiao)
            video_dir = raiz / "site" / "videos"
            video_dir.mkdir(parents=True)
            visuais = self._visuais_mock(raiz / "media", criar_imagens=True)

            class FakeCommunicate:
                def __init__(self, texto, _voice, **kwargs):
                    self.texto = texto

                async def stream(self):
                    yield {"type": "audio", "data": b"mock-audio"}
                    for indice, palavra in enumerate(self.texto.split()):
                        yield {"type": "WordBoundary", "offset": indice * 3_050_000, "duration": 1_500_000, "text": palavra}

            from PIL import Image

            def verificar_frames(comando, **_kwargs):
                image_inputs = [Path(comando[i + 1]) for i, value in enumerate(comando[:-1]) if value == "-i" and str(comando[i + 1]).endswith(".jpg")]
                self.assertEqual(len(image_inputs), 9)
                self.assertEqual(len(set(image_inputs)), 9)
                filtro = comando[comando.index("-filter_complex") + 1]
                count = len(visuais)
                self.assertIn(f"concat=n={count + 1}", filtro)
                self.assertEqual(filtro.count("zoompan="), count)
                self.assertIn("trim=duration=", filtro)
                self.assertIn("subtitles=", filtro)
                for frame in image_inputs:
                    with Image.open(frame) as imagem:
                        self.assertEqual(imagem.size, (1080, 1920))
                Path(comando[-1]).write_bytes(b"mock-mp4")
                return SimpleNamespace(returncode=0, stdout="", stderr="")

            with patch.object(video_render, "MEMORIA", memoria), patch.object(
                video_render, "VIDEO_DIR", video_dir
            ), patch.dict(
                "os.environ", {"SITE_BASE_URL": "https://example.github.io/vida-de-t1-"}
            ), patch.dict(
                sys.modules,
                {"edge_tts": SimpleNamespace(Communicate=FakeCommunicate)},
            ), patch.object(
                video_render.shutil, "which", return_value="ffmpeg"
            ), patch.object(
                video_render, "_duracao_ffprobe", return_value=47.0
            ), patch.object(
                video_render.subprocess, "run", side_effect=verificar_frames
            ):
                resultado = video_render.renderizar_video("guioes/2026-12-09.json", visuais)

            self.assertTrue(Path(resultado["video"]).is_file())
            salvo = json.loads(ficheiro.read_text(encoding="utf-8"))
            self.assertEqual(
                salvo["url_video"],
                "https://example.github.io/vida-de-t1-/videos/2026-12-09.mp4",
            )

    def test_gerar_no_mesmo_dia_reutiliza_decisao_e_retorna_ao_render(self):
        from datetime import datetime, timezone

        with tempfile.TemporaryDirectory() as nome:
            raiz = Path(nome)
            memoria = raiz / "memoria"
            guioes = memoria / "guioes"
            site = raiz / "site"
            guioes.mkdir(parents=True)
            site.mkdir()
            videos = site / "videos"
            videos.mkdir()
            dia = datetime.now(timezone.utc).date().isoformat()
            (memoria / "registo_diario.md").write_text(
                "| data | modelo | pilar | formato | produto | afiliado |\n"
                "|---|---|---|---|---|---|\n"
                f"| {dia} | modelo | dicas | lista | - | nao |\n",
                encoding="utf-8",
            )
            guiao = self._guiao()
            guiao["data"] = dia
            guiao["id"] = dia
            guiao_path = guioes / f"{dia}.json"
            guiao_path.write_text(json.dumps(guiao), encoding="utf-8")
            url = f"https://example.github.io/vida-de-t1-/videos/{dia}.mp4"

            with patch.object(ceo, "MEM", memoria), patch.object(
                ceo, "SITE", site
            ), patch.object(
                ceo.controlo, "pausado", return_value=False
            ), patch.object(
                ceo.motor, "executar_agente", side_effect=AssertionError("não deve pedir LLM")
            ), patch.object(
                ceo.motor,
                "executar_ferramenta",
                return_value={"clipes": self._visuais_mock(raiz / "media"),
                              "visuais": self._visuais_mock(raiz / "media"), "creditos": []},
            ), patch(
                "agentes.conteudo.ciclo.main", return_value=0
            ), patch(
                "agentes.conteudo.editor_video.renderizar",
                return_value={"url_video": url},
            ) as renderizar, patch(
                "builtins.print"
            ):
                self.assertEqual(ceo.main(["--etapa", "gerar"]), 0)

            args = renderizar.call_args.args
            self.assertEqual(args[0], f"guioes/{dia}.json")
            self.assertEqual(len(args), 1)

    def test_legendas_tem_tres_a_cinco_palavras_e_cartao_preto_com_avisos(self):
        from PIL import Image

        with tempfile.TemporaryDirectory() as nome:
            destino = Path(nome) / "legendas.srt"
            limites = [
                {"offset": indice * 0.3, "duration": 0.25, "text": palavra}
                for indice, palavra in enumerate("um dois tres quatro cinco seis sete oito nove dez onze doze".split())
            ]
            video_render._escrever_srt_sincronizado(limites, destino)
            blocos = [parte for parte in destino.read_text(encoding="utf-8").split("\n\n") if parte.strip()]
            textos = [parte.splitlines()[-1] for parte in blocos]
            self.assertTrue(all(3 <= len(texto.split()) <= 5 for texto in textos))
            self.assertFalse(any("afiliado" in texto.lower() for texto in textos))
            sem_afiliado = Path(nome) / "sem-afiliado.jpg"
            com_afiliado = Path(nome) / "com-afiliado.jpg"
            video_render._criar_ecra_final(sem_afiliado, False)
            video_render._criar_ecra_final(com_afiliado, True)
            with Image.open(sem_afiliado) as imagem:
                self.assertEqual(imagem.size, (1080, 1920))
                self.assertEqual(imagem.getpixel((0, 0)), (0, 0, 0))
            self.assertNotEqual(sem_afiliado.read_bytes(), com_afiliado.read_bytes())

    def test_duracoes_dos_clipes_seguem_os_wordboundary_dos_quatro_blocos(self):
        limites = []
        for indice in range(160):
            limites.append({"offset": indice * 0.3, "duration": 0.2, "text": "palavra"})
        duracoes = video_render._duracoes_batidas(limites, ["palavra " * 39, "palavra " * 39, "palavra " * 42, "palavra " * 40])
        self.assertEqual(len(duracoes), 4)
        self.assertAlmostEqual(sum(duracoes), 160 * 0.3 - 0.1, places=5)
        self.assertTrue(all(duracao > 0 for duracao in duracoes))

    def test_oito_visuais_dividem_os_blocos_e_ficam_sincronizados_ao_audio(self):
        limites = [
            {"offset": indice * 0.3, "duration": 0.2, "text": "palavra"}
            for indice in range(160)
        ]
        linhas = ["palavra " * 39, "palavra " * 39, "palavra " * 42, "palavra " * 40]
        duracoes = video_render._duracoes_visuais(limites, linhas, 47.9)
        self.assertEqual(len(duracoes), 8)
        self.assertAlmostEqual(sum(duracoes), 47.9, places=5)
        self.assertTrue(all(4.5 <= duracao <= 7.5 for duracao in duracoes))

    def test_planeamento_dinamico_aceita_blocos_de_4_11_e_17_segundos(self):
        linhas = ["a b c d", "e f g h", "i j k l", "m n o p"]
        duracoes_bloco = [4.0, 11.0, 17.0, 15.0]
        limites = []
        inicio = 0.0
        for linha, duracao in zip(linhas, duracoes_bloco):
            palavras = linha.split()
            for indice, palavra in enumerate(palavras):
                offset = inicio + (indice + 1) * duracao / len(palavras) - 0.01
                limites.append({"offset": offset, "duration": 0.01, "text": palavra})
            inicio += duracao
        duracoes, quantidades = video_render._planejar_visuais(limites, linhas, 47.0)
        self.assertEqual(quantidades, [1, 2, 3, 3])
        self.assertEqual(len(duracoes), 9)
        self.assertAlmostEqual(sum(duracoes), 47.0, places=6)
        self.assertTrue(all(d > 0 for d in duracoes))

    def test_ffprobe_define_a_duracao_do_audio(self):
        with patch.object(video_render.shutil, "which", return_value="ffprobe"), patch.object(
            video_render.subprocess, "run", return_value=SimpleNamespace(stdout="48.75")
        ) as executar:
            self.assertEqual(video_render._duracao_ffprobe("voz.mp3"), 48.75)
        self.assertIn("-show_entries", executar.call_args.args[0])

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
            memoria, ficheiro = self._preparar_memoria(Path(nome))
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
            ), patch.object(ceo, "MEM", memoria), patch.dict(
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
            ) as publicar, patch.object(ceo.controlo, "pausado", return_value=False), patch("builtins.print"):
                self.assertEqual(ceo.publicar(), 0)

            self.assertEqual(urlopen.call_args.args[0].method, "HEAD")
            listar.assert_called_once_with()
            publicar.assert_called_once_with("guioes/2026-12-09.json", "canal-1")

    def test_http_diferente_de_200_impede_chamada_ao_buffer(self):
        with tempfile.TemporaryDirectory() as nome:
            memoria, ficheiro = self._preparar_memoria(Path(nome))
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
            ), patch.object(ceo, "MEM", memoria), patch.dict(
                "os.environ", {"SITE_BASE_URL": "https://example.github.io/vida-de-t1-"}
            ), patch.object(
                ceo.urllib.request, "urlopen", return_value=resposta
            ), patch.object(
                gestor_publicacao, "listar_canais"
            ) as listar, patch.object(ceo.controlo, "pausado", return_value=False), patch("builtins.print"):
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
