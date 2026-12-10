import unittest

from tools.conformidade import validar_conteudo
from tools.video_prep import preparar_storyboard
from tests.conteudo_ficticio import LINHAS_LONGAS


class ConformidadeTest(unittest.TestCase):
    def setUp(self):
        self.guiao = {
            "titulo": "Uma casa mais simples",
            "gancho": "O Mikey encontrou uma ideia prática.",
            "linhas": LINHAS_LONGAS.copy(),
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

    def test_aceita_guiao_de_160_palavras(self):
        guiao = dict(self.guiao)
        guiao["linhas"] = LINHAS_LONGAS.copy()
        guiao["storyboard"] = preparar_storyboard(guiao)
        palavras = sum(len(linha.split()) for linha in guiao["linhas"])
        self.assertEqual(palavras, 160)
        resultado = validar_conteudo(guiao)
        self.assertTrue(resultado["aprovado"], resultado["motivos"])

    def test_intervalo_95_a_165_palavras_inclusivo(self):
        palavras_base = " ".join(LINHAS_LONGAS).split()
        for quantidade in (95, 165):
            palavras = palavras_base[:quantidade]
            cortes = (0, quantidade // 4, quantidade // 2, (3 * quantidade) // 4, quantidade)
            guiao = dict(self.guiao)
            guiao["linhas"] = [" ".join(palavras[cortes[i]:cortes[i + 1]]) for i in range(4)]
            guiao["storyboard"] = preparar_storyboard(guiao)
            with self.subTest(palavras=quantidade):
                self.assertTrue(validar_conteudo(guiao)["aprovado"])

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

    def test_permite_contagem_tematicas_simples(self):
        guiao = dict(self.guiao)
        guiao["linhas"] = LINHAS_LONGAS.copy()
        guiao["titulo"] = "2 tipos de imigrantes e dois erros de quem monta o primeiro T1"

        resultado = validar_conteudo(guiao)
        self.assertTrue(resultado["aprovado"], resultado["motivos"])

    def test_bloqueia_precos_percentagens_e_metricas(self):
        for frase in ("Custa 5 euros.", "A poupan?a ? 10%.", "A casa mede 12 metros."):
            guiao = dict(self.guiao, linhas=LINHAS_LONGAS.copy())
            guiao["linhas"][0] += " " + frase
            resultado = validar_conteudo(guiao)
            with self.subTest(frase=frase):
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
