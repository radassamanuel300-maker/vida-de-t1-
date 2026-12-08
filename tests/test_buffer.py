import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import buffer
from tools.video_prep import preparar_storyboard


class BufferTest(unittest.TestCase):
    def _aprovado(self, video_url=None):
        guiao = {
            "estado": "aprovado",
            "com_afiliado": False,
            "titulo": "Uma casa mais simples",
            "linhas": [
                "O Mikey olha para a divisão.",
                "Uma mudança pequena pode ajudar.",
                "Escolhe o que faz sentido para ti.",
                "Segue o canal para mais ideias.",
            ],
            "legenda": "Conteúdo criado com ajuda de IA.",
            "hashtags": ["#vidadet1"],
        }
        guiao["storyboard"] = preparar_storyboard(guiao)
        if video_url:
            guiao["video_url"] = video_url
        return guiao

    def test_nao_contacta_buffer_sem_video_renderizado(self):
        with patch.object(
            buffer,
            "ler_memoria",
            side_effect=[
                json.dumps({
                    "aprovado_pelo_dono": True,
                    "ficheiro_guiao": "guioes/hoje.json",
                }),
                json.dumps(self._aprovado()),
            ],
        ), patch.object(buffer, "listar_canais") as listar:
            with self.assertRaisesRegex(ValueError, "MP4"):
                buffer.publicar_aprovado("aprovacoes_dono/hoje.json", "canal")
        listar.assert_not_called()

    def test_nao_agenda_sem_aprovacao_explicita_do_dono(self):
        with patch.object(
            buffer,
            "ler_memoria",
            return_value=json.dumps({
                "aprovado_pelo_dono": False,
                "ficheiro_guiao": "guioes/hoje.json",
            }),
        ):
            with self.assertRaises(PermissionError):
                buffer.publicar_aprovado("aprovacoes_dono/hoje.json", "canal")

    def test_nao_aceita_guiao_como_aprovacao_do_dono(self):
        with patch.object(buffer, "ler_memoria") as ler:
            with self.assertRaises(PermissionError):
                buffer.publicar_aprovado("guioes/hoje.json", "canal")
        ler.assert_not_called()

    def test_aprovacao_nao_pode_apontar_fora_da_pasta_de_guioes(self):
        with patch.object(
            buffer,
            "ler_memoria",
            return_value=json.dumps({
                "aprovado_pelo_dono": True,
                "ficheiro_guiao": "../site/produtos.json",
            }),
        ), self.assertRaises(PermissionError):
            buffer._ler_publicacao_aprovada("aprovacoes_dono/hoje.json")

    def test_limite_x_permite_um_link_apos_dois_posts_sem_link(self):
        with tempfile.TemporaryDirectory() as temporario:
            with patch.object(buffer, "MEMORIA", Path(temporario)):
                ficheiro = Path(temporario) / "publicacoes.json"
                ficheiro.write_text(
                    json.dumps({"x_total": 2, "x_com_link": 0, "submissoes": []}),
                    encoding="utf-8",
                )
                buffer._reservar_publicacao("guioes/a.json", "x", "twitter", True)
                dados = json.loads(ficheiro.read_text(encoding="utf-8"))
                self.assertEqual((dados["x_total"], dados["x_com_link"]), (3, 1))
                with self.assertRaises(PermissionError):
                    buffer._reservar_publicacao("guioes/b.json", "x", "twitter", True)


if __name__ == "__main__":
    unittest.main()
