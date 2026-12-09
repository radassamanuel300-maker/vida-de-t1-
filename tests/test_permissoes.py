import unittest
from pathlib import Path

from agentes.comum import permissoes


class PermissoesTest(unittest.TestCase):
    def test_matriz_define_os_catorze_cargos(self):
        self.assertEqual(len(permissoes.cargos()), 14)

    def test_cargos_com_acesso_exclusivo_sao_restritos(self):
        self.assertEqual(
            permissoes.permissoes_do_cargo("Roteirista"),
            frozenset({"memoria_ler", "memoria_escrever"}),
        )
        self.assertEqual(
            permissoes.permissoes_do_cargo("Humanizador"),
            frozenset({"memoria_ler", "memoria_escrever"}),
        )
        self.assertEqual(
            permissoes.permissoes_do_cargo("Programador"),
            frozenset({"aliexpress_converter"}),
        )
        self.assertEqual(
            permissoes.permissoes_do_cargo("Gestor de Publicação"),
            frozenset({"buffer_listar_canais", "buffer_publicar_aprovado"}),
        )
        self.assertIn(
            "video_render_gerar",
            permissoes.permissoes_do_cargo("Editor de Vídeo"),
        )
        for cargo in permissoes.cargos():
            if cargo != "editor-video":
                self.assertNotIn(
                    "video_render_gerar",
                    permissoes.permissoes_do_cargo(cargo),
                )

    def test_conformidade_nao_pode_publicar(self):
        with self.assertRaises(PermissionError):
            permissoes.verificar_permissao("Conformidade", "buffer_publicar_aprovado")

    def test_cargo_desconhecido_falha_fechado(self):
        with self.assertRaises(ValueError):
            permissoes.permissoes_do_cargo("cargo-inventado")

    def test_todos_os_cargos_tem_skill_e_escrita_tem_escopo(self):
        raiz = Path(__file__).resolve().parents[1]
        for identificador in permissoes.cargos():
            with self.subTest(cargo=identificador):
                self.assertTrue((raiz / "skills" / identificador / "SKILL.md").is_file())
        permissoes.validar_escrita_memoria("Roteirista", "guioes/hoje.json")
        with self.assertRaises(PermissionError):
            permissoes.validar_escrita_memoria("Roteirista", "estrategia.json")
        with self.assertRaises(PermissionError):
            permissoes.validar_escrita_memoria("CEO", "../estrategia.json")


if __name__ == "__main__":
    unittest.main()
