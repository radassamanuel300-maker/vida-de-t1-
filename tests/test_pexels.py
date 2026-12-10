import json
from io import BytesIO
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError
from unittest.mock import patch

from agentes.comum import permissoes
from tools import pexels


class _Response:
    def __init__(self, value):
        self.value = value

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, *_args):
        return self.value


def _candidate(identity, query):
    return {
        "id": identity, "url": f"https://media.example/{identity}.jpg",
        "source_url": f"https://source.example/{identity}", "provider": "Pixabay",
        "title": query, "author": "Contributor", "width": 1080, "height": 1920,
        "kind": "image",
    }


def _jpeg_bytes():
    from PIL import Image

    image = Image.new("RGB", (900, 1200), (40, 60, 80))
    buffer = BytesIO()
    image.save(buffer, format="JPEG")
    return buffer.getvalue()


class MediaCascadeTest(unittest.TestCase):
    def _guiao(self):
        return {"data": "2026-12-10", "storyboard": {"batidas": [{}, {}, {}, {}]}}

    def test_coverr_usa_filtro_free_urls_user_agent_e_chave_no_header(self):
        requests = []

        def fake_open(request, timeout):
            requests.append(request)
            return _Response(json.dumps({"hits": [{
                "id": "coverr-1", "title": "Apartment", "max_width": 1080,
                "max_height": 1920,
                "urls": {"mp4": "https://cdn.example/coverr.mp4"},
            }]}).encode())

        with patch.object(pexels.urllib.request, "urlopen", side_effect=fake_open):
            candidates = pexels._coverr("small apartment", "mock-only-secret")
        self.assertEqual(len(candidates), 1)
        self.assertIn("urls=true", requests[0].full_url)
        self.assertIn("filter=is_premium%3Afalse", requests[0].full_url)
        self.assertEqual(requests[0].get_header("X-api-key"), "mock-only-secret")
        self.assertEqual(requests[0].get_header("User-agent"), pexels.USER_AGENT)

    def test_unsplash_public_auth_is_client_id_and_download_event_is_retained(self):
        requests = []

        def fake_open(request, timeout):
            requests.append(request)
            return _Response(json.dumps({"results": [{
                "id": "unsplash-1", "width": 1080, "height": 1920,
                "urls": {"raw": "https://images.unsplash.com/photo?id=abc"},
                "links": {"html": "https://unsplash.com/photos/one",
                          "download_location": "https://api.unsplash.com/photos/one/download"},
                "user": {"name": "Photo Author"},
            }]}).encode())

        with patch.object(pexels.urllib.request, "urlopen", side_effect=fake_open):
            candidates = pexels._unsplash("small apartment", "access-mock")
        self.assertEqual(candidates[0]["download_location"], "https://api.unsplash.com/photos/one/download")
        self.assertEqual(requests[0].get_header("Authorization"), "Client-ID access-mock")
        self.assertIn("&w=1200&fm=jpg&q=85", candidates[0]["url"])

    def test_wikimedia_accepts_only_supported_large_media_and_rejects_maps(self):
        payload = {"query": {"pages": [
            {"pageid": 1, "title": "File:map.jpg", "imageinfo": [{"mime": "image/jpeg", "width": 1200, "height": 900, "url": "https://x/map.jpg"}]},
            {"pageid": 2, "title": "File:small.jpg", "imageinfo": [{"mime": "image/jpeg", "width": 640, "height": 480, "url": "https://x/small.jpg"}]},
            {"pageid": 3, "title": "File:animated.gif", "imageinfo": [{"mime": "image/gif", "width": 1200, "height": 900, "url": "https://x/animated.gif"}]},
            {"pageid": 4, "title": "File:vector.svg", "imageinfo": [{"mime": "image/svg+xml", "width": 1200, "height": 900, "url": "https://x/vector.svg"}]},
            {"pageid": 5, "title": "File:room.webm", "imageinfo": [{"mime": "video/webm", "width": 1280, "height": 720, "url": "https://x/room.webm"}]},
        ]}}
        with patch.object(pexels, "_json_request", return_value=payload) as request:
            candidates = pexels._wikimedia("cozy apartment")
        self.assertEqual([item["id"] for item in candidates], ["5"])
        self.assertEqual(candidates[0]["kind"], "video")
        self.assertEqual(request.call_args.args[1]["iiprop"], "url|mime|size")

    def test_cascata_mantem_oito_media_unicas_e_respeita_prioridade(self):
        chamadas = []

        def coverr(query, _key):
            chamadas.append(("Coverr", query))
            raise TimeoutError("mock Coverr indisponivel")

        def pixabay(query, _key):
            chamadas.append(("Pixabay", query))
            return [_candidate("item-" + str(len(chamadas)), query)]

        def fake_download(request, timeout):
            return _Response(_jpeg_bytes())

        providers = (("Coverr", "unused", coverr), ("Pixabay", "unused", pixabay))
        with tempfile.TemporaryDirectory() as folder, patch.object(
            pexels, "_providers", return_value=providers
        ), patch.object(pexels.urllib.request, "urlopen", side_effect=fake_download):
            result = pexels.descarregar_clipes(self._guiao(), folder)
            from PIL import Image
            with Image.open(result["visuais"][0]["path"]) as image:
                self.assertEqual(image.mode, "RGB")
                self.assertEqual(image.size, (1080, 1920))
        visuals = result["visuais"]
        self.assertEqual(len(visuals), 8)
        self.assertEqual(len({item["url"] for item in visuals}), 8)
        self.assertEqual(result["media_real_por_bloco"], [2, 2, 2, 2])
        self.assertTrue(all(item["provider"] == "Pixabay" for item in visuals))
        self.assertEqual(chamadas[0][0], "Coverr")
        self.assertTrue(all(Path(item["path"]).suffix == ".jpg" for item in visuals))

    def test_http_403_em_candidato_tenta_o_candidato_seguinte(self):
        requests = []

        def search(query, _key):
            return [
                _candidate("bad-" + query.replace(" ", "-"), query),
                _candidate("good-" + query.replace(" ", "-"), query),
            ]

        def fake_download(request, timeout):
            requests.append(request.full_url)
            if "/bad-" in request.full_url:
                raise HTTPError(request.full_url, 403, "Forbidden", {}, None)
            return _Response(_jpeg_bytes())

        with tempfile.TemporaryDirectory() as folder, patch.object(
            pexels, "_providers", return_value=(("Coverr", "key", search),)
        ), patch.object(pexels.urllib.request, "urlopen", side_effect=fake_download):
            result = pexels.descarregar_clipes(self._guiao(), folder, [1, 1, 1, 1])
        self.assertEqual(result["media_real_por_bloco"], [1, 1, 1, 1])
        self.assertTrue(all("good-" in url for url in requests if "/bad-" not in url))

    def test_fundo_escuro_reserva_quarto_bloco_mas_primeiros_tres_precisam_media_real(self):
        def search(query, _key):
            if query in {"Lisbon street", "cozy apartment"}:
                return []
            return [_candidate("id-" + query.replace(" ", "-"), query)]

        def fail(_query):
            return []

        def fake_download(request, timeout):
            return _Response(_jpeg_bytes())

        providers = (("Pixabay", "key", search), ("Openverse", "", fail))
        with tempfile.TemporaryDirectory() as folder, patch.object(
            pexels, "_providers", return_value=providers
        ), patch.object(pexels.urllib.request, "urlopen", side_effect=fake_download):
            result = pexels.descarregar_clipes(self._guiao(), folder)
            self.assertEqual(result["media_real_por_bloco"], [2, 2, 2, 0])
            self.assertEqual([item["kind"] for item in result["visuais"][-2:]], ["fallback_dark", "fallback_dark"])
            self.assertTrue(all(Path(item["path"]).stat().st_size > 100 for item in result["visuais"][-2:]))

        with tempfile.TemporaryDirectory() as folder, patch.object(
            pexels, "_providers", return_value=(("Openverse", "", fail),)
        ):
            with self.assertRaisesRegex(RuntimeError, "Nenhuma midia real valida em qualquer bloco"):
                pexels.descarregar_clipes(self._guiao(), folder)

        def fourth_block_only(query, _key):
            if query in {"Lisbon street", "cozy apartment"}:
                return [_candidate("fourth-" + query.replace(" ", "-"), query)]
            return []

        with tempfile.TemporaryDirectory() as folder, patch.object(
            pexels, "_providers", return_value=(("Pixabay", "key", fourth_block_only),)
        ), patch.object(pexels.urllib.request, "urlopen", side_effect=fake_download):
            result = pexels.descarregar_clipes(self._guiao(), folder)
            self.assertEqual(result["media_real_por_bloco"], [0, 0, 0, 2])

    def test_cache_da_mesma_data_e_apagada_antes_de_nova_busca(self):
        def search(query, _key):
            return [_candidate("fresh-" + query.replace(" ", "-"), query)]

        def fake_download(request, timeout):
            return _Response(_jpeg_bytes())

        providers = (("Pixabay", "key", search),)
        with tempfile.TemporaryDirectory() as folder, patch.object(
            pexels, "_providers", return_value=providers
        ), patch.object(pexels.urllib.request, "urlopen", side_effect=fake_download):
            stale = Path(folder) / "2026-12-10-media-old.jpg"
            stale.write_bytes(b"old")
            result = pexels.descarregar_clipes(self._guiao(), folder)
            self.assertFalse(stale.exists())
            self.assertEqual(len(result["visuais"]), 8)

    def test_permissoes_da_cascata_continuam_apenas_editoriais(self):
        permissoes.verificar_permissao("diretor-arte", "pexels_descarregar_clipes")
        permissoes.verificar_permissao("editor-video", "pexels_descarregar_clipes")
        with self.assertRaises(PermissionError):
            permissoes.verificar_permissao("roteirista", "pexels_descarregar_clipes")


if __name__ == "__main__":
    unittest.main()
