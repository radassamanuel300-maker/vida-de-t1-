from pathlib import Path
import unittest


class RepositorioUtf8Test(unittest.TestCase):
    def test_todos_os_ficheiros_de_texto_do_repo_sao_utf8_estrito(self):
        raiz = Path(__file__).resolve().parents[1]
        extensoes = {".md", ".json", ".py", ".txt"}
        invalidos = []
        ficheiros = [
            caminho
            for caminho in raiz.rglob("*")
            if ".git" not in caminho.parts
            and caminho.is_file()
            and caminho.suffix.lower() in extensoes
        ]
        for caminho in ficheiros:
            try:
                caminho.read_bytes().decode("utf-8", "strict")
            except UnicodeDecodeError as erro:
                invalidos.append(f"{caminho.relative_to(raiz)}: byte {erro.start}")
        self.assertTrue(ficheiros, "Nenhum ficheiro de texto foi encontrado")
        self.assertEqual(invalidos, [], "Ficheiros que não decodificam como UTF-8: " + ", ".join(invalidos))


if __name__ == "__main__":
    unittest.main()
