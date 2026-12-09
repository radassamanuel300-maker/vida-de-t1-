import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agentes.conteudo import ciclo
from tools.video_prep import preparar_storyboard


class CicloRegeneracaoTest(unittest.TestCase):
    def setUp(self):
        self.dia = "2026-12-09"
        self.linhas_validas = [
            "O Mikey observa a sala e encontra formas simples de organizar cada canto da casa.",
            "Afasta os moveis da passagem e deixa a luz chegar a toda a divisao durante o dia.",
            "Usa prateleiras para guardar objetos sem ocupar o chao nem bloquear janelas da sala.",
            "Experimenta esta mudanca ao teu ritmo e segue o canal para ideias praticas no teu T1.",
        ]
        self.guiao_valido = {
            "titulo": "Ideias simples para a casa",
            "gancho": self.linhas_validas[0],
            "linhas": self.linhas_validas,
            "legenda": "Conteudo criado com ajuda de IA.",
            "hashtags": ["#vidadet1"],
        }
        self.guiao_valido["storyboard"] = preparar_storyboard(self.guiao_valido)

    def _executar(self, guiao_anterior, forcar=False, revisoes=None):
        revisoes = list(revisoes or [])
        with tempfile.TemporaryDirectory() as nome:
            memoria = Path(nome) / "memoria"
            guioes = memoria / "guioes"
            guioes.mkdir(parents=True)
            (memoria / "tarefas_hoje.json").write_text(json.dumps({
                "data": self.dia,
                "pilar": "casa pequena",
                "formato": "dicas",
                "ideia": "Organizar a sala sem medidas nem quantidades.",
                "produto_id": None,
                "com_afiliado": False,
                "hora_publicacao": "18:00",
            }), encoding="utf-8")
            caminho = guioes / f"{self.dia}.json"
            caminho.write_text(json.dumps(guiao_anterior), encoding="utf-8")
            chamadas = []

            def gerar(tarefa, produto, feedback=None):
                chamadas.append(("roteirista", feedback))
                return dict(self.guiao_valido), "roteirista-mock"

            def humanizar(guiao, produto=None):
                chamadas.append(("humanizador", None))
                return guiao, "humanizador-mock", []

            def revisar(_guiao, _tarefa, _produto):
                chamadas.append(("conformidade", None))
                if revisoes:
                    return revisoes.pop(0)
                return True, [], "conformidade-mock"

            with patch.object(ciclo, "MEM", memoria), patch.object(
                ciclo, "SITE", memoria.parent / "site"
            ), patch.object(ciclo.texto, "hoje", return_value=self.dia), patch.object(
                ciclo.controlo, "pausado", return_value=False
            ), patch.object(ciclo.roteirista, "gerar", side_effect=gerar), patch.object(
                ciclo.humanizador, "humanizar", side_effect=humanizar
            ), patch.object(ciclo.diretor_arte, "preparar_storyboard", side_effect=preparar_storyboard), patch.object(
                ciclo.conformidade, "revisar_modelo", side_effect=revisar
            ), patch("builtins.print"):
                resultado = ciclo.main(forcar=forcar)
            guardado = json.loads(caminho.read_text(encoding="utf-8"))
            return resultado, chamadas, guardado

    def test_regenera_guiao_existente_reprovado_na_revalidacao(self):
        antigo = {
            **self.guiao_valido,
            "estado": "aprovado",
            "linhas": [
                "O Mikey observa a sala pequena e tenta explicar uma forma simples de organizar cada canto da casa.",
                "Afasta o sofa dez centimetros da parede e repara como muda a sensacao visual do espaco.",
                "Prateleiras altas ajudam a guardar livros e objetos sem ocupar o chao nem bloquear a luz natural.",
                "Escolhe caixas iguais para arrumar objetos de outra estacao e mantem cada canto mais tranquilo.",
            ],
            "com_afiliado": False,
        }
        resultado, chamadas, guardado = self._executar(antigo)
        self.assertEqual(resultado, 0)
        self.assertEqual([chamada[0] for chamada in chamadas], ["roteirista", "humanizador", "conformidade"])
        self.assertTrue(any("palavras" in motivo or "numero" in motivo or "medida" in motivo for motivo in chamadas[0][1]))
        self.assertEqual(guardado["estado"], "aprovado")
        self.assertEqual(len(guardado["linhas"]), 4)
        self.assertTrue(35 <= sum(len(line.split()) for line in guardado["linhas"]) <= 70)
        self.assertFalse(any("dez centimetros" in line.lower() for line in guardado["linhas"]))

    def test_forcar_regenera_guiao_existente_ainda_valido(self):
        valido = {**self.guiao_valido, "estado": "aprovado", "com_afiliado": False, "produto_id": None}
        resultado, chamadas, guardado = self._executar(valido, forcar=True)
        self.assertEqual(resultado, 0)
        self.assertEqual([chamada[0] for chamada in chamadas], ["roteirista", "humanizador", "conformidade"])
        self.assertEqual(guardado["estado"], "aprovado")
        self.assertIn("do zero", chamadas[0][1][0])

    def test_tenta_tres_rondas_e_envia_cada_motivo_ao_roteirista(self):
        antigo = {**self.guiao_valido, "estado": "rejeitado", "com_afiliado": False}
        revisoes = [
            (False, ["primeiro motivo"], "conf-1"),
            (False, ["segundo motivo"], "conf-2"),
            (True, [], "conf-3"),
        ]
        resultado, chamadas, guardado = self._executar(antigo, revisoes=revisoes)
        chamadas_roteiro = [chamada[1] for chamada in chamadas if chamada[0] == "roteirista"]
        self.assertEqual(resultado, 0)
        self.assertEqual(len(chamadas_roteiro), 3)
        self.assertIn("primeiro motivo", chamadas_roteiro[1])
        self.assertIn("segundo motivo", chamadas_roteiro[2])
        self.assertEqual(len(guardado["rondas"]), 3)


if __name__ == "__main__":
    unittest.main()
