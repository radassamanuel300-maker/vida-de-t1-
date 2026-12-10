import unittest

from agentes.comum import motor, texto


class TextoJsonTest(unittest.TestCase):
    def test_extrai_objeto_de_markdown_com_prosa_e_json_em_maiusculas(self):
        resultado = texto.extrair_json('Resposta:\n```JSON\n{"linhas": ["um", "dois"]}\n```\nFim.')
        self.assertEqual(resultado, {"linhas": ["um", "dois"]})

    def test_extrai_primeiro_objeto_valido_apesar_de_chaveta_na_prosa(self):
        resultado = texto.extrair_json('JSON pedido: {não JSON}\nResultado: {"aprovado": true}')
        self.assertEqual(resultado, {"aprovado": True})

    def test_erro_json_invalido_inclui_linha_e_coluna(self):
        with self.assertRaisesRegex(ValueError, r"linha \d+, coluna \d+"):
            texto.extrair_json('```json\n{"linhas": [}\n```')

    def test_argumentos_tool_call_aceitam_json_cercado_por_markdown(self):
        argumentos = motor._argumentos_tool('```json\n{"caminho":"voz.md"}\n```')
        self.assertEqual(argumentos, {"caminho": "voz.md"})


if __name__ == "__main__":
    unittest.main()
