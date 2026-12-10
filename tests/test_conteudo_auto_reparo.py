import json
import unittest
from unittest.mock import patch

from agentes.conteudo import humanizador, roteirista
from tests.conteudo_ficticio import LINHAS_LONGAS


def _json(linhas):
    return json.dumps({"titulo": "Casa pr?tica", "gancho": linhas[0], "linhas": linhas,
                       "legenda": "Conte?do criado com ajuda de IA.", "hashtags": ["vidadet1"]}, ensure_ascii=False)


class AutoReparoTest(unittest.TestCase):
    def test_roteirista_corrige_ate_dois_erros_com_contexto_exato(self):
        respostas = ["{}", _json(LINHAS_LONGAS)]
        pedidos = []
        def executar(_cargo, mensagens, **_kwargs):
            pedidos.append(mensagens[-1]["content"])
            return respostas.pop(0), "mock"
        with patch.object(roteirista.motor, "executar_agente", side_effect=executar):
            resultado, _ = roteirista.gerar({"ideia": "2 tipos de imigrantes"}, None)
        self.assertEqual(len(resultado["linhas"]), 4)
        self.assertEqual(len(pedidos), 2)
        self.assertIn("Campo linhas", pedidos[1])

    def test_humanizador_repete_com_motivo_e_aceita_contagem_tematica(self):
        mal = ["uma frase"] * 4
        boas = LINHAS_LONGAS.copy()
        boas[0] = "2 tipos de imigrantes podem notar diferen?as na rotina de um T1. Cada pessoa organiza a casa ? sua maneira. Em vez de comparar culturas, repara no que torna o teu espa?o c?modo e f?cil de usar."
        original = {"linhas": boas.copy(), "legenda": "Conte?do criado com ajuda de IA."}
        respostas = [_json(mal), json.dumps({"linhas": boas, "legenda": original["legenda"], "alteracoes": []}, ensure_ascii=False)]
        pedidos = []
        def executar(_cargo, mensagens, **_kwargs):
            pedidos.append(mensagens[-1]["content"])
            return respostas.pop(0), "mock"
        with patch.object(humanizador.motor, "executar_agente", side_effect=executar):
            resultado, _, _ = humanizador.humanizar(original)
        self.assertEqual(len(resultado["linhas"]), 4)
        self.assertEqual(len(pedidos), 2)
        self.assertIn("foram devolvidas", pedidos[1])

    def test_roteirista_desiste_depois_de_dois_auto_ajustes(self):
        with patch.object(roteirista.motor, "executar_agente", return_value=("{}", "mock")) as executar:
            with self.assertRaisesRegex(ValueError, "apos 2 auto-ajustes"):
                roteirista.gerar({"ideia": "erros primeiro T1"}, None)
        self.assertEqual(executar.call_count, 3)


if __name__ == "__main__":
    unittest.main()
