import unittest
from io import BytesIO
from unittest.mock import patch

from tools import pexels, video_render


class LegendaAssTest(unittest.TestCase):
    def test_ass_tres_a_cinco_palavras_e_estilo_inferior(self):
        import tempfile
        from pathlib import Path

        limites = [
            {"offset": i * 0.3, "duration": 0.25, "text": p}
            for i, p in enumerate(
                "um dois tres quatro cinco seis sete oito nove dez".split()
            )
        ]
        with tempfile.TemporaryDirectory() as nome:
            destino = Path(nome) / "legendas.ass"
            video_render._escrever_ass_sincronizado(limites, destino)
            texto = destino.read_text(encoding="utf-8")
        self.assertIn("Style: Padrao,Arial,54,", texto)
        self.assertIn("&H00FFFFFF", texto)  # branco
        self.assertIn("&H00000000", texto)  # borda preta
        self.assertIn(",2,2,40,40,320,1", texto)  # sombra, Alignment=2, MarginV=320
        dialogos = [l for l in texto.splitlines() if l.startswith("Dialogue:")]
        self.assertTrue(dialogos)
        for d in dialogos:
            fala = d.split(",", 9)[-1]
            self.assertTrue(3 <= len(fala.split()) <= 5, fala)

    def test_ffmpeg_exige_ass_existente(self):
        with self.assertRaises(ValueError):
            video_render._executar_ffmpeg([], "voz.mp3", "v.mp4", ".", [1])

    def test_rate_fixo_mais_6(self):
        self.assertEqual(video_render.RATE_VOZ, "+6%")
        self.assertEqual(video_render.TEMPO_CARTAO_FINAL, 2.5)


class CenasTest(unittest.TestCase):
    def test_blacklist_rejeita_ruido_e_aceita_sala(self):
        for titulo in ("fone black friday sale", "liquidificador smoothie",
                       "roteador wifi", "barril de oleo", "screenshot desktop"):
            self.assertIsNone(
                pexels._candidate("x", "https://m.example/x.jpg", "https://s.example/x",
                                  "Pixabay", titulo, "", 1080, 1920, "image"),
                titulo,
            )
        self.assertIsNotNone(
            pexels._candidate("ok", "https://m.example/ok.jpg", "https://s.example/ok",
                              "Pixabay", "sala de apartamento pequena", "", 1080, 1920, "image")
        )

    def test_coverr_filtro_premium_e_ai(self):
        import json as _json

        vistos = []

        class Resp:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self):
                return _json.dumps({"hits": []}).encode()

        def fake(request, timeout):
            vistos.append(request.full_url)
            return Resp()

        with patch.object(pexels.urllib.request, "urlopen", side_effect=fake):
            pexels._coverr("apartment", "chave-mock")
        self.assertIn("is_premium%3Afalse", vistos[0])
        self.assertIn("is_ai_generated%3Afalse", vistos[0])

    def test_exif_transpose_corrige_foto_virada(self):
        from PIL import Image, ImageOps

        # Foto guardada "deitada" (orientation=6): transpose deve rodar para retrato.
        img = Image.new("RGB", (1200, 900), (200, 30, 30))
        exif = img.getexif()
        exif[274] = 6  # rotate 90 CW needed
        buf = BytesIO()
        img.save(buf, format="JPEG", exif=exif)
        buf.seek(0)
        with Image.open(buf) as original:
            corrigida = ImageOps.exif_transpose(original)
        self.assertEqual(corrigida.size, (900, 1200))

    def test_download_aplica_exif_antes_do_crop(self):
        import tempfile
        from pathlib import Path
        from PIL import Image

        img = Image.new("RGB", (1200, 900), (10, 120, 10))
        exif = img.getexif()
        exif[274] = 6
        buf = BytesIO()
        img.save(buf, format="JPEG", exif=exif)
        dados = buf.getvalue()

        class Resp:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self, *a, **k): return dados

        with tempfile.TemporaryDirectory() as nome, patch.object(
            pexels.urllib.request, "urlopen", return_value=Resp()
        ):
            destino = Path(nome) / "foto"
            guardado, _kind = pexels._download("https://m.example/foto.jpg", destino)
            with Image.open(guardado) as foto:
                self.assertEqual(foto.size, (1080, 1920))

    def test_creditos_so_no_cartao_nao_na_legenda(self):
        guiao = {"legenda": "Dicas.\n\nCreditos visuais: Pixabay / Ana.",
                 "storyboard": {"batidas": [{}, {}, {}, {}]}}
        resultado = {"visuais": [], "creditos": [
            {"provider": "Pixabay", "author": "Ana", "title": "sala", "url": "https://s.example/1"},
            {"provider": "Pixabay", "author": "Ana", "title": "cozinha", "url": "https://s.example/2"},
        ]}
        atualizado = pexels.incorporar_resultado(guiao, resultado)
        self.assertNotIn("Creditos visuais", atualizado["legenda"])
        self.assertEqual(atualizado["creditos_visuais"], resultado["creditos"])


if __name__ == "__main__":
    unittest.main()
