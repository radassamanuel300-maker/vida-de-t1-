import unittest

from tools.conformidade import validar_conteudo
from tools.video_prep import preparar_storyboard


class ConformidadeTest(unittest.TestCase):
    def setUp(self):
        self.guiao = {
            "titulo": "Uma casa mais simples",
            "gancho": "O Mikey encontrou uma ideia prática.",
            "linhas": [
                "O Mikey olha para a divisão.",
                "Uma mudança pequena pode ajudar.",
                "Escolhe o que faz sentido para ti.",
                "Segue o canal para mais ideias.",
            ],
            "legenda": (
                "Link de afiliado: podemos receber uma comissão, sem custo extra para ti. "
                "Conteúdo criado com ajuda de IA."
            ),
            "hashtags": ["#vidadet1"],
            "com_afiliado": True,
        }

    def test_conteudo_pt_pt_com_avisos_e_storyboard_passa(self):
        guiao = dict(self.guiao)
        guiao["storyboard"] = preparar_storyboard(guiao)
        resultado = validar_conteudo(guiao)
        self.assertTrue(resultado["aprovado"], resultado["motivos"])

    def test_bloqueia_numeros_inventados_experiencia_e_temu(self):
        for frase in ("regra dos 15 minutos", "eu testei isto", "Temu"):
            with self.subTest(frase=frase):
                guiao = dict(self.guiao, linhas=[frase])
                resultado = validar_conteudo(guiao)
                self.assertFalse(resultado["aprovado"])

    def test_bloqueia_percentagem_euro_e_falta_de_avisos(self):
        for frase in ("Poupa 10%.", "Custa 5€.", "Uma ideia simples."):
            with self.subTest(frase=frase):
                guiao = dict(self.guiao, legenda=frase)
                resultado = validar_conteudo(guiao)
                self.assertFalse(resultado["aprovado"])

    def test_rejeita_storyboard_fora_dos_tempos(self):
        guiao = dict(self.guiao)
        guiao["storyboard"] = preparar_storyboard(guiao)
        guiao["storyboard"]["batidas"][0]["fim_segundos"] = 7
        resultado = validar_conteudo(guiao)
        self.assertFalse(resultado["aprovado"])
        self.assertIn("tempos", " ".join(resultado["motivos"]))


if __name__ == "__main__":
    unittest.main()
