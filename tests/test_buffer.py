import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import buffer
from tools.video_prep import preparar_storyboard


class BufferTest(unittest.TestCase):
    def setUp(self):
        temporario = tempfile.TemporaryDirectory()
        self.addCleanup(temporario.cleanup)
        patch_memoria = patch.object(buffer, "MEMORIA", Path(temporario.name))
        patch_memoria.start()
        self.addCleanup(patch_memoria.stop)

    def _aprovado(self, url_video=None):
        guiao = {
            "estado": "aprovado",
            "com_afiliado": False,
            "titulo": "Uma casa mais simples",
            "linhas": [
                'O Mikey observa a sala e encontra uma forma simples de organizar cada canto da casa.',
                'Afasta os moveis da passagem e deixa a luz chegar a toda a divisao durante o dia.',
                'Usa prateleiras para guardar objetos sem ocupar o chao nem bloquear a janela da sala.',
                'Experimenta esta mudanca ao teu ritmo e segue o canal para ideias praticas no teu T1.',
            ],
            "legenda": "Conteúdo criado com ajuda de IA.",
            "hashtags": ["#vidadet1"],
        }
        guiao["storyboard"] = preparar_storyboard(guiao)
        if url_video:
            guiao["url_video"] = url_video
        return guiao

    def test_nao_contacta_buffer_sem_url_mp4(self):
        with patch.object(
            buffer,
            "ler_memoria",
            return_value=json.dumps(self._aprovado()),
        ), patch.object(buffer, "listar_canais") as listar:
            with self.assertRaisesRegex(ValueError, "MP4"):
                buffer.publicar_aprovado("guioes/hoje.json", "canal")
        listar.assert_not_called()

    def test_pausa_publicacao_impede_todas_as_chamadas_ao_buffer(self):
        with tempfile.TemporaryDirectory() as temporario:
            memoria = Path(temporario)
            (memoria / "PAUSA_PUBLICACAO").write_text("pausa", encoding="utf-8")
            with patch.object(buffer, "MEMORIA", memoria), patch.object(
                buffer, "_graphql"
            ) as graphql:
                resultado = buffer.publicar_aprovado("caminho-invalido", "canal")
                canais = buffer.listar_canais()
            self.assertTrue(resultado["pausado"])
            self.assertEqual(canais, [])
            graphql.assert_not_called()

    def test_nao_agenda_guiao_nao_aprovado_pela_conformidade(self):
        guiao = self._aprovado()
        guiao["estado"] = "pendente"
        with patch.object(
            buffer,
            "ler_memoria",
            return_value=json.dumps(guiao),
        ):
            with self.assertRaises(PermissionError):
                buffer.publicar_aprovado("guioes/hoje.json", "canal")

    def test_nao_aceita_ficheiro_fora_de_memoria_guioes(self):
        with patch.object(buffer, "ler_memoria") as ler:
            with self.assertRaises(PermissionError):
                buffer.publicar_aprovado("../site/guiao.json", "canal")
        ler.assert_not_called()

    def test_veto_deterministico_impede_contacto_com_buffer(self):
        guiao = self._aprovado("https://cdn.example/video.mp4")
        guiao["titulo"] = "Poupa 20 euros"
        with patch.object(
            buffer,
            "ler_memoria",
            return_value=json.dumps(guiao),
        ), patch.object(buffer, "listar_canais") as listar:
            with self.assertRaisesRegex(PermissionError, "Veto da Conformidade"):
                buffer.publicar_aprovado("memoria/guioes/hoje.json", "canal")
        listar.assert_not_called()

    def test_agenda_guiao_conforme_com_video_mp4(self):
        guiao = self._aprovado("https://cdn.example/video.mp4")
        with patch.object(
            buffer, "ler_memoria", return_value=json.dumps(guiao)
        ), patch.object(
            buffer,
            "listar_canais",
            return_value=[{
                "id": "canal",
                "desligado": False,
                "bloqueado": False,
                "rede": "instagram",
            }],
        ), patch.object(
            buffer,
            "_reservar_publicacao",
            return_value=0,
        ) as reservar, patch.object(
            buffer, "_graphql", return_value={"createPost": {"__typename": "PostActionSuccess"}}
        ) as graphql, patch.object(buffer, "_confirmar_publicacao") as confirmar:
            resultado = buffer.publicar_aprovado("guioes/hoje.json", "canal")

        self.assertTrue(resultado["agendado"])
        self.assertEqual(reservar.call_args.args[0], "guioes/hoje.json")
        graphql.assert_called_once()
        self.assertEqual(
            graphql.call_args.args[1]["input"]["assets"][0]["video"]["url"],
            "https://cdn.example/video.mp4",
        )
        confirmar.assert_called_once_with(0)

    def test_url_de_video_exige_https_e_extensao_mp4(self):
        for url in (
            "http://cdn.example/video.mp4",
            "https://cdn.example/video.mov",
            "https://user:password@cdn.example/video.mp4",
            "https://cdn.example/video.mp4?ref=sample",
        ):
            with self.subTest(url=url), patch.object(
                buffer,
                "ler_memoria",
                return_value=json.dumps(self._aprovado(url)),
            ), patch.object(buffer, "listar_canais") as listar:
                with self.assertRaisesRegex(ValueError, "HTTPS.*MP4"):
                    buffer.publicar_aprovado("guioes/hoje.json", "canal")
                listar.assert_not_called()

    def test_limite_x_permite_um_link_apos_dois_posts_sem_link(self):
        with tempfile.TemporaryDirectory() as temporario:
            with patch.object(buffer, "MEMORIA", Path(temporario)):
                ficheiro = Path(temporario) / "publicacoes.json"
                ficheiro.write_text(
                    json.dumps({"x_total": 2, "x_com_link": 0, "submissoes": []}),
                    encoding="utf-8",
                )
                buffer._reservar_publicacao("guioes/a.json", "x", "twitter", True, "hash-a")
                dados = json.loads(ficheiro.read_text(encoding="utf-8"))
                self.assertEqual((dados["x_total"], dados["x_com_link"]), (3, 1))
                with self.assertRaises(PermissionError):
                    buffer._reservar_publicacao("guioes/b.json", "x", "twitter", True, "hash-b")

    def test_mesma_versao_no_canal_e_nova_versao_no_mesmo_dia(self):
        with tempfile.TemporaryDirectory() as temporario:
            with patch.object(buffer, "MEMORIA", Path(temporario)):
                buffer._reservar_publicacao("guioes/hoje.json", "canal", "instagram", False, "hash-a")
                self.assertIsNone(buffer._reservar_publicacao(
                    "guioes/hoje.json", "canal", "instagram", False, "hash-a"
                ))
                self.assertEqual(buffer._reservar_publicacao(
                    "guioes/hoje.json", "canal", "instagram", False, "hash-b"
                ), 1)

    def test_reexecucao_identica_e_idempotente_sem_chamar_api(self):
        guiao = self._aprovado("https://cdn.example/video.mp4")
        with tempfile.TemporaryDirectory() as temporario:
            with patch.object(buffer, "MEMORIA", Path(temporario)), patch.object(
                buffer, "ler_memoria", return_value=json.dumps(guiao)
            ), patch.object(
                buffer, "listar_canais", return_value=[{
                    "id": "canal", "desligado": False, "bloqueado": False,
                    "rede": "instagram",
                }]
            ), patch.object(
                buffer, "_graphql", return_value={"createPost": {"__typename": "PostActionSuccess"}}
            ) as graphql:
                first = buffer.publicar_aprovado("guioes/hoje.json", "canal")
                second = buffer.publicar_aprovado("guioes/hoje.json", "canal")
        self.assertTrue(first["agendado"])
        self.assertTrue(second["idempotente"])
        self.assertEqual(second["estado"], "ja_submetido")
        graphql.assert_called_once()

    def test_hash_da_publicacao_inclui_texto_e_url_video(self):
        original = buffer.calcular_hash_publicacao("legenda", "https://cdn/a.mp4")
        self.assertNotEqual(original, buffer.calcular_hash_publicacao("legenda nova", "https://cdn/a.mp4"))
        self.assertNotEqual(original, buffer.calcular_hash_publicacao("legenda", "https://cdn/b.mp4"))


if __name__ == "__main__":
    unittest.main()
