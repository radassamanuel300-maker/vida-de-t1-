import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from tools import imagem_ia
from tests.conteudo_ficticio import LINHAS_LONGAS
from tools.video_prep import preparar_storyboard


class ImagemIATest(unittest.TestCase):
    def test_compatibilidade_de_imagem_gera_so_fundos_escuros_sem_rede(self):
        guiao = {"id": "teste-imagens", "linhas": LINHAS_LONGAS.copy()}
        guiao["storyboard"] = preparar_storyboard(guiao)
        with tempfile.TemporaryDirectory() as diretorio, patch.object(
            imagem_ia, "VIDEO_DIR", Path(diretorio)
        ):
            resultado = imagem_ia.gerar_cenas(guiao)
            self.assertEqual(len(resultado["cenas"]), 4)
            for item in resultado["cenas"]:
                self.assertEqual(item["origem"], "fundo_escuro")
                with Image.open(item["caminho"]) as imagem:
                    self.assertEqual(imagem.size, (1080, 1920))
                    self.assertLess(max(imagem.getpixel((500, 500))), 40)


if __name__ == "__main__":
    unittest.main()
