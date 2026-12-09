import unittest

from tools.conformidade import validar_conteudo
from tools.video_prep import preparar_storyboard


class ConformidadeTest(unittest.TestCase):
    def setUp(self):
        self.guiao = {
            "titulo": "Uma casa mais simples",
            "gancho": "O Mikey encontrou uma ideia prática.",
            "linhas": [
                'O Mikey observa a sala e encontra formas simples de organizar cada canto da casa.',
                'Afasta os moveis da passagem e deixa a luz chegar a toda a divisao durante o dia.',
                'Usa prateleiras para guardar objetos sem ocupar o chao nem bloquear janelas da sala.',
                'Experimenta esta mudanca ao teu ritmo e segue o canal para ideias praticas no teu T1.',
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

    def test_aceita_guiao_bom_com_39_palavras(self):
        guiao = dict(self.guiao)
        guiao["linhas"] = [
            "O Mikey observa a sala e encontra formas de organizar cada canto.",
            "Afasta os moveis da passagem e deixa a luz entrar.",
            "Usa prateleiras para libertar o chao e guardar objetos.",
            "Segue para mais ideias praticas para uma casa.",
        ]
        guiao["storyboard"] = preparar_storyboard(guiao)
        palavras = sum(len(linha.split()) for linha in guiao["linhas"])
        self.assertEqual(palavras, 39)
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

    def test_bloqueia_medida_inventada_por_extenso(self):
        guiao = dict(self.guiao)
        guiao["linhas"] = ["Afasta o sofa dez centimetros da parede."]
        resultado = validar_conteudo(guiao)
        self.assertFalse(resultado["aprovado"])
        self.assertTrue(any("medida por extenso" in motivo for motivo in resultado["motivos"]))

    def test_bloqueia_numero_escrito_por_extenso(self):
        guiao = dict(self.guiao)
        guiao["linhas"] = ["Dois passos simples ajudam a organizar a sala."]
        resultado = validar_conteudo(guiao)
        self.assertFalse(resultado["aprovado"])
        self.assertTrue(any("numero por extenso" in motivo for motivo in resultado["motivos"]))

    def test_rejeita_storyboard_fora_dos_tempos(self):
        guiao = dict(self.guiao)
        guiao["storyboard"] = preparar_storyboard(guiao)
        guiao["storyboard"]["batidas"][0]["fim_segundos"] = 7
        resultado = validar_conteudo(guiao)
        self.assertFalse(resultado["aprovado"])
        self.assertIn("tempos", " ".join(resultado["motivos"]))


if __name__ == "__main__":
    unittest.main()
