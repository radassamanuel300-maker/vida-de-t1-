import json
import os
import sys
import tempfile
import unittest
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agentes.ceo import ceo
from agentes.conteudo import gestor_publicacao
from tools import pexels, video_render
from tools import buffer
from tools.video_prep import preparar_storyboard
from tests.conteudo_ficticio import LINHAS_LONGAS


class _RespostaHTTP:
    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def getcode(self):
        return 200


class FluxoDiarioE2ETest(unittest.TestCase):
    def _media_mock(self, guiao, diretorio=None, quantidades=None):
        if diretorio is None:
            diretorio = guiao.get("_test_video_dir") or tempfile.gettempdir()
        quantidades = quantidades or (2, 2, 2, 2)
        diretorio = Path(diretorio)
        diretorio.mkdir(parents=True, exist_ok=True)
        visuals = []
        for index in range(sum(quantidades)):
            path = diretorio / f"visual-{index}.jpg"
            path.write_bytes(b"mock-image")
            block = next(i for i in range(4) if index < sum(quantidades[:i + 1]))
            visuals.append({"path": str(path), "kind": "image", "block": block})
        return {"clipes": visuals, "visuais": visuals, "creditos": [],
                "media_real_por_bloco": [2, 2, 2, 2]}

    def test_pausa_publicacao_no_ceo_termina_sem_verificar_video_ou_buffer(self):
        with tempfile.TemporaryDirectory() as nome:
            memoria = Path(nome)
            (memoria / "PAUSA_PUBLICACAO").write_text("pausa", encoding="utf-8")
            with patch.object(ceo, "MEM", memoria), patch.object(
                ceo.controlo, "pausado", return_value=False
            ), patch.object(ceo, "verificar_mp4_http_200") as head, patch.object(
                gestor_publicacao, "listar_canais"
            ) as listar, patch("builtins.print"):
                self.assertEqual(ceo.publicar(), 0)
            head.assert_not_called()
            listar.assert_not_called()

    def test_publicar_continua_apos_canal_ja_submetido_e_reexecucao_e_idempotente(self):
        with tempfile.TemporaryDirectory() as nome:
            raiz = Path(nome)
            memoria = raiz / "memoria"
            (memoria / "guioes").mkdir(parents=True)
            dia = datetime.now(timezone.utc).date().isoformat()
            caminho = memoria / "guioes" / f"{dia}.json"
            url = f"https://example.github.io/vida-de-t1-/videos/{dia}.mp4"
            guiao = {
                "id": dia,
                "estado": "aprovado",
                "com_afiliado": False,
                "titulo": "Dicas para a casa",
                "linhas": ["Uma dica simples para organizar a casa."],
                "legenda": "Versão nova do vídeo.",
                "url_video": url,
            }
            caminho.write_text(json.dumps(guiao), encoding="utf-8")
            hash_antigo = buffer.calcular_hash_publicacao("versao antiga", url)
            hash_novo = buffer.calcular_hash_publicacao(guiao["legenda"], url)
            self.assertNotEqual(hash_antigo, hash_novo)
            hashes_submetidos = {("canal-a", hash_novo)}
            chamadas = []

            def publicar(_ficheiro, canal_id):
                chamadas.append(canal_id)
                atual = buffer.calcular_hash_publicacao(guiao["legenda"], url)
                chave = (canal_id, atual)
                if chave in hashes_submetidos:
                    return {"agendado": True, "idempotente": True, "estado": "ja_submetido"}
                hashes_submetidos.add(chave)
                return {"agendado": True, "estado": "PostActionSuccess"}

            canais = [
                {"id": "canal-a", "rede": "instagram", "desligado": False, "bloqueado": False},
                {"id": "canal-b", "rede": "tiktok", "desligado": False, "bloqueado": False},
            ]
            with patch.object(ceo, "MEM", memoria), patch.object(
                ceo, "_ficheiro_guiao_hoje", return_value=(dia, caminho)
            ), patch.object(ceo.controlo, "pausado", return_value=False), patch.object(
                ceo, "verificar_mp4_http_200", return_value=200
            ), patch.object(
                gestor_publicacao, "listar_canais", return_value=canais
            ), patch.object(gestor_publicacao, "publicar", side_effect=publicar), patch(
                "builtins.print"
            ), patch.dict(os.environ, {"SITE_BASE_URL": "https://example.github.io/vida-de-t1-"}):
                self.assertEqual(ceo.publicar(), 0)
                primeira_ronda = list(chamadas)
                chamadas.clear()
                self.assertEqual(ceo.publicar(), 0)

            self.assertEqual(primeira_ronda, ["canal-a", "canal-b"])
            self.assertEqual(chamadas, ["canal-a", "canal-b"])

    def test_gerar_depois_publicar_com_servicos_externos_simulados(self):
        with tempfile.TemporaryDirectory() as nome:
            raiz = Path(nome)
            memoria = raiz / "memoria"
            guioes = memoria / "guioes"
            site = raiz / "site"
            videos = site / "videos"
            guioes.mkdir(parents=True)
            videos.mkdir(parents=True)
            dia = datetime.now(timezone.utc).date().isoformat()
            guiao_path = guioes / f"{dia}.json"
            data_guiao = {
                "id": dia,
                "data": dia,
                "idioma": "pt-BR",
                "estado": "aprovado",
                "com_afiliado": False,
                "titulo": "Ideias simples para a casa",
                "linhas": LINHAS_LONGAS.copy(),
                "legenda": "Conteúdo criado com ajuda de IA.",
            }
            data_guiao["storyboard"] = preparar_storyboard(data_guiao)

            def criar_guiao_aprovado(forcar=False):
                guiao_path.write_text(
                    json.dumps(data_guiao, ensure_ascii=False), encoding="utf-8"
                )
                return 0

            class FakeCommunicate:
                def __init__(self, texto, _voz, **kwargs):
                    self.texto = texto

                async def stream(self):
                    yield {"type": "audio", "data": b"mock-audio"}
                    palavras = self.texto.split()
                    cortes = [4.0, 11.0, 17.0, 15.0]
                    inicio, indice = 0.0, 0
                    for quantidade, duracao in zip((39, 39, 41, 41), cortes):
                        for posicao in range(quantidade):
                            palavra = palavras[indice]
                            indice += 1
                            offset = inicio + posicao * duracao / quantidade
                            extensao = duracao / quantidade
                            yield {
                                "type": "WordBoundary",
                                "offset": round(offset * 10_000_000),
                                "duration": round(extensao * 10_000_000),
                                "text": palavra,
                            }
                        inicio += duracao

            def fake_ffmpeg(comando, **_kwargs):
                ffmpeg_commands.append(comando)
                Path(comando[-1]).write_bytes(b"mock-mp4")
                return SimpleNamespace(returncode=0, stdout="", stderr="")

            ffmpeg_commands = []

            with ExitStack() as stack:
                stack.enter_context(patch.object(ceo, "MEM", memoria))
                stack.enter_context(patch.object(ceo, "SITE", site))
                stack.enter_context(patch.object(ceo, "_ficheiro_guiao_hoje", return_value=(dia, guiao_path)))
                stack.enter_context(patch.object(ceo.controlo, "pausado", return_value=False))
                stack.enter_context(patch.object(ceo.controlo, "registar_sucesso"))
                llm = stack.enter_context(patch.object(ceo.motor, "executar_agente", return_value=(json.dumps({
                    "pilar": "dicas",
                    "formato": "lista de 3 dicas",
                    "ideia": "Uma rotina simples para a casa.",
                    "produto_id": None,
                    "com_afiliado": False,
                    "hora_publicacao": "18:00",
                    "nota": "",
                }), "llm-mock")))
                stack.enter_context(patch("agentes.conteudo.ciclo.main", side_effect=criar_guiao_aprovado))
                stack.enter_context(patch.object(ceo.motor, "executar_ferramenta", side_effect=lambda _cargo, ferramenta, args: (
                    self._media_mock(args["guiao"], videos)
                    if ferramenta == "pexels_descarregar_clipes"
                    else video_render.renderizar_video(args["ficheiro"], args.get("clipes"))
                )))
                stack.enter_context(patch.object(
                    pexels, "descarregar_clipes",
                    side_effect=lambda guiao, quantidades=None: self._media_mock(guiao, videos, quantidades),
                ))
                stack.enter_context(patch.object(video_render, "MEMORIA", memoria))
                stack.enter_context(patch.object(video_render, "VIDEO_DIR", videos))
                stack.enter_context(patch.dict(os.environ, {"SITE_BASE_URL": "https://example.github.io/vida-de-t1-"}))
                stack.enter_context(patch.dict(sys.modules, {"edge_tts": SimpleNamespace(Communicate=FakeCommunicate)}))
                stack.enter_context(patch.object(video_render.shutil, "which", return_value="ffmpeg"))
                stack.enter_context(patch.object(video_render, "_duracao_ffprobe", return_value=47.0))
                stack.enter_context(patch.object(video_render.subprocess, "run", side_effect=fake_ffmpeg))
                head = stack.enter_context(patch.object(ceo.urllib.request, "urlopen", return_value=_RespostaHTTP()))
                channels = stack.enter_context(patch.object(gestor_publicacao, "listar_canais", return_value=[{
                    "id": "buffer-channel-mock",
                    "rede": "instagram",
                    "desligado": False,
                    "bloqueado": False,
                }]))
                buffer_publish = stack.enter_context(patch.object(gestor_publicacao, "publicar", return_value={"estado": "PostActionSuccess"}))
                stack.enter_context(patch("builtins.print"))
                self.assertEqual(ceo.main(["--etapa", "gerar"]), 0)
                llm.assert_called_once()
                saved = json.loads(guiao_path.read_text(encoding="utf-8"))
                self.assertEqual(
                    saved["url_video"],
                    f"https://example.github.io/vida-de-t1-/videos/{dia}.mp4",
                )
                self.assertTrue((videos / f"{dia}.mp4").is_file())
                filtro = ffmpeg_commands[0][ffmpeg_commands[0].index("-filter_complex") + 1]
                self.assertEqual(filtro.count("zoompan="), 9)
                self.assertIn("concat=n=10", filtro)

                self.assertEqual(ceo.main(["--etapa", "publicar"]), 0)

            self.assertEqual(head.call_args.args[0].method, "HEAD")
            channels.assert_called_once_with()
            buffer_publish.assert_called_once_with(f"guioes/{dia}.json", "buffer-channel-mock")


if __name__ == "__main__":
    unittest.main()
