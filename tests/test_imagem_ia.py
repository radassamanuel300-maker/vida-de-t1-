import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from agentes.comum import permissoes
from tools import imagem_ia


class ImagemIATest(unittest.TestCase):
    def guiao(self):
        return {
            "id": "teste-imagens",
            "storyboard": {"batidas": [{"visual": f"sala {i}"} for i in range(4)]},
        }

    def imagem_png(self):
        buffer = io.BytesIO()
        Image.new("RGB", (768, 1344), "#f5c542").save(buffer, format="PNG")
        return buffer.getvalue()

    def test_pollinations_guarda_quatro_cenas_1080x1920_sem_nvidia(self):
        with tempfile.TemporaryDirectory() as diretorio:
            with patch.object(imagem_ia, "VIDEO_DIR", Path(diretorio)), patch.object(
                imagem_ia, "_obter_pollinations", return_value=self.imagem_png()
            ) as pollinations, patch.object(imagem_ia, "_obter_nvidia") as nvidia:
                resultado = imagem_ia.gerar_cenas(self.guiao())
            self.assertEqual(len(resultado["cenas"]), 4)
            self.assertEqual(pollinations.call_count, 4)
            nvidia.assert_not_called()
            for item in resultado["cenas"]:
                with Image.open(item["caminho"]) as imagem:
                    self.assertEqual(imagem.size, (1080, 1920))

    def test_fallback_nvidia_so_com_optin_de_licenca(self):
        with tempfile.TemporaryDirectory() as diretorio, patch.dict(
            os.environ, {"NVIDIA_NIM_PRODUCTION_LICENSED": "true", "NVIDIA_API_KEY": "test-key"}
        ), patch.object(imagem_ia, "VIDEO_DIR", Path(diretorio)), patch.object(
            imagem_ia, "_obter_pollinations", side_effect=TimeoutError
        ), patch.object(imagem_ia, "_obter_nvidia", return_value=self.imagem_png()) as nvidia:
            resultado = imagem_ia.gerar_cenas(self.guiao())
        self.assertEqual([item["origem"] for item in resultado["cenas"]], ["nvidia-nim"] * 4)
        self.assertEqual(nvidia.call_count, 4)

    def test_fallback_local_e_permissao_exclusiva_do_diretor_de_arte(self):
        with tempfile.TemporaryDirectory() as diretorio, patch.dict(
            os.environ, {"NVIDIA_NIM_PRODUCTION_LICENSED": "true", "NVIDIA_API_KEY": "test-key"}
        ), patch.object(imagem_ia, "VIDEO_DIR", Path(diretorio)), patch.object(
            imagem_ia, "_obter_pollinations", side_effect=TimeoutError
        ), patch.object(imagem_ia, "_obter_nvidia", side_effect=TimeoutError):
            resultado = imagem_ia.gerar_cenas(self.guiao())
        self.assertEqual([item["origem"] for item in resultado["cenas"]], ["local"] * 4)
        permissoes.verificar_permissao("diretor-arte", "imagem_ia_gerar_cenas")
        with self.assertRaises(PermissionError):
            permissoes.verificar_permissao("editor-video", "imagem_ia_gerar_cenas")


if __name__ == "__main__":
    unittest.main()
