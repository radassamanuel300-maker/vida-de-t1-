import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from agentes.comum import permissoes
from tools import pexels
from tests.conteudo_ficticio import LINHAS_LONGAS
from tools.video_prep import preparar_storyboard


class _Response:
    def __init__(self, value):
        self.value = value

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return self.value


class PexelsTest(unittest.TestCase):
    def _guiao(self):
        guiao = {
            "id": "pexels-test",
            "estado": "aprovado",
            "linhas": LINHAS_LONGAS.copy(),
        }
        guiao["storyboard"] = preparar_storyboard(guiao)
        return guiao

    def test_pesquisa_clips_verticais_guarda_creditos_e_nao_prefixa_chave(self):
        pedidos = []

        def fake_urlopen(pedido, timeout):
            pedidos.append(pedido)
            if pedido.full_url.startswith(pexels.VIDEO_SEARCH):
                video = {
                    "id": 17,
                    "url": "https://www.pexels.com/video/example-17/",
                    "video_files": [
                        {
                            "link": "https://videos.pexels.com/4k.mp4",
                            "width": 2160,
                            "height": 3840,
                            "file_type": "video/mp4",
                            "file_size": 80_000_000,
                        },
                        {
                            "link": "https://videos.pexels.com/hd-light.mp4",
                            "width": 720,
                            "height": 1280,
                            "file_type": "video/mp4",
                            "file_size": 4_000_000,
                        },
                    ],
                    "user": {"name": "Autora Exemplo", "url": "https://www.pexels.com/@autora/"},
                }
                return _Response(json.dumps({"videos": [video]}).encode())
            return _Response(b"fake-video-bytes")

        with tempfile.TemporaryDirectory() as nome, patch.dict(
            "os.environ", {"PEXELS_API_KEY": "secret-mock-value"}
        ), patch.object(pexels.urllib.request, "urlopen", side_effect=fake_urlopen):
            resultado = pexels.descarregar_clipes(self._guiao(), Path(nome))

        self.assertEqual(len(resultado["clipes"]), 4)
        self.assertEqual(len(resultado["creditos"]), 4)
        self.assertEqual(resultado["creditos"][0]["autor"], "Autora Exemplo")
        self.assertEqual(len(pedidos), 8)
        api_pedido = pedidos[0]
        self.assertIn("portrait", api_pedido.full_url)
        self.assertEqual(api_pedido.get_header("Authorization"), "secret-mock-value")
        self.assertNotIn("Bearer", api_pedido.get_header("Authorization"))
        download_requests = [pedido.full_url for pedido in pedidos if "videos.pexels.com" in pedido.full_url]
        self.assertEqual(download_requests, ["https://videos.pexels.com/hd-light.mp4"] * 4)
        self.assertTrue(all(Path(item["path"]).suffix == ".mp4" for item in resultado["clipes"]))

    def test_fallback_v1_search_ou_fundo_escuro_sem_imagens_generativas(self):
        pedidos = []
        photo = Image.new("RGB", (40, 60), "#ccbb99")
        import io
        data = io.BytesIO()
        photo.save(data, format="JPEG")

        def fake_urlopen(pedido, timeout):
            pedidos.append(pedido.full_url)
            if pedido.full_url.startswith(pexels.VIDEO_SEARCH):
                return _Response(b'{"videos":[]}')
            if pedido.full_url.startswith(pexels.PHOTO_SEARCH):
                return _Response(json.dumps({"photos": [{
                    "src": {"large2x": "https://images.pexels.com/photo.jpg"},
                    "photographer": "Fotógrafo", "url": "https://www.pexels.com/photo/1/",
                }]}).encode())
            return _Response(data.getvalue())

        with tempfile.TemporaryDirectory() as nome, patch.dict(
            "os.environ", {"PEXELS_API_KEY": "secret-mock-value"}
        ), patch.object(pexels.urllib.request, "urlopen", side_effect=fake_urlopen):
            resultado = pexels.descarregar_clipes(self._guiao(), Path(nome))
        self.assertTrue(any(url.startswith(pexels.PHOTO_SEARCH) for url in pedidos))
        self.assertEqual(resultado["clipes"][0]["tipo"], "imagem")
        self.assertEqual(resultado["creditos"][0]["autor"], "Fotógrafo")

        with tempfile.TemporaryDirectory() as nome, patch.dict("os.environ", {"PEXELS_API_KEY": ""}), patch.object(
            pexels.urllib.request, "urlopen"
        ) as urlopen:
            fallback = pexels.descarregar_clipes(self._guiao(), Path(nome))
            with Image.open(fallback["clipes"][0]["path"]) as imagem:
                self.assertEqual(imagem.size, (1080, 1920))
                self.assertLess(max(imagem.getpixel((500, 500))), 40)
        urlopen.assert_not_called()

    def test_permissoes_pexels_sao_apenas_diretor_de_arte_e_editor(self):
        permissoes.verificar_permissao("diretor-arte", "pexels_descarregar_clipes")
        permissoes.verificar_permissao("editor-video", "pexels_descarregar_clipes")
        with self.assertRaises(PermissionError):
            permissoes.verificar_permissao("roteirista", "pexels_descarregar_clipes")

    def test_creditos_incorporados_na_legenda_com_link_visivel_pexels(self):
        guiao = {"legenda": "Uma ideia para a casa."}
        atualizado = pexels.incorporar_resultado(guiao, {
            "clipes": [],
            "creditos": [
                {"autor": "Autora Um", "url": "https://www.pexels.com/@uma/"},
                {"autor": "Autor Dois", "url": "https://www.pexels.com/@dois/"},
            ],
        })
        self.assertIn("Pexels (https://www.pexels.com/)", atualizado["legenda"])
        self.assertIn("Autora Um", atualizado["legenda"])
        self.assertIn("Autor Dois", atualizado["legenda"])
        reserva = pexels.incorporar_resultado(atualizado, {"clipes": [], "creditos": []})
        self.assertNotIn("Pexels", reserva["legenda"])


if __name__ == "__main__":
    unittest.main()
