import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agentes.conteudo import ciclo
from tools.conformidade import tem_numero_ou_medida, validar_conteudo
from tools.video_prep import preparar_storyboard
from tests.conteudo_ficticio import LINHAS_LONGAS


class CicloRegeneracaoTest(unittest.TestCase):
    def setUp(self):
        self.dia = "2026-12-09"
        self.linhas_validas = LINHAS_LONGAS.copy()
        self.guiao_valido = {
            "idioma": "pt-BR",
            "titulo": "Ideias simples para a casa",
            "gancho": self.linhas_validas[0],
            "linhas": self.linhas_validas,
            "legenda": "Conteudo criado com ajuda de IA.",
            "hashtags": ["#vidadet1"],
        }
        self.guiao_valido["storyboard"] = preparar_storyboard(self.guiao_valido)

    def _executar(self, guiao_anterior, forcar=False, revisoes=None, humanizer_fails=False, pilar="casa pequena", formato="dicas"):
        revisoes = list(revisoes or [])
        with tempfile.TemporaryDirectory() as nome:
            memoria = Path(nome) / "memoria"
            guioes = memoria / "guioes"
            guioes.mkdir(parents=True)
            (memoria / "tarefas_hoje.json").write_text(json.dumps({
                "data": self.dia,
                "pilar": pilar,
                "formato": formato,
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
                if humanizer_fails:
                    raise ValueError("estrutura invalida apos reparacao")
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
        self.assertTrue(95 <= sum(len(line.split()) for line in guardado["linhas"]) <= 165)
        self.assertFalse(any("dez centimetros" in line.lower() for line in guardado["linhas"]))

    def test_regenera_guiao_sem_idioma_ptbr_mesmo_se_o_texto_passa(self):
        antigo = {**self.guiao_valido, "estado": "aprovado", "com_afiliado": False}
        antigo.pop("idioma")
        resultado, chamadas, guardado = self._executar(antigo)
        self.assertEqual(resultado, 0)
        self.assertEqual(chamadas[0][0], "roteirista")
        self.assertTrue(any("pt-BR" in motivo for motivo in chamadas[0][1]))
        self.assertEqual(guardado["idioma"], "pt-BR")

    def test_usa_reserva_do_roteirista_se_humanizador_falhar(self):
        antigo = {**self.guiao_valido, "estado": "rejeitado", "com_afiliado": False}
        resultado, chamadas, guardado = self._executar(antigo, humanizer_fails=True)
        self.assertEqual(resultado, 0)
        self.assertEqual(guardado["estado"], "aprovado")
        self.assertEqual(guardado["modelos"]["humanizador"], "reserva-roteirista")
        self.assertTrue(any("humanizador falhou" in aviso.lower() for aviso in guardado["alteracoes_humanizador"]))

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

    def test_roteiro_de_custos_valido_sem_valores_monetarios(self):
        """Roteiro de pilar custos/comparacao aprovado sem euros, reais, porcentagens ou medidas."""
        antigo = {
            **self.guiao_valido,
            "estado": "rejeitado",
            "com_afiliado": False,
            "pilar": "custos",
            "formato": "comparação de custos",
        }
        revisoes = [
            (False, ["primeiro motivo"], "conf-1"),
            (True, [], "conf-2"),
        ]
        resultado, chamadas, guardado = self._executar(
            antigo, revisoes=revisoes, pilar="custos", formato="comparação de custos",
        )
        self.assertEqual(resultado, 0)
        self.assertEqual(guardado["estado"], "aprovado")
        self.assertEqual(guardado["pilar"], "custos")
        self.assertEqual(guardado["formato"], "comparação de custos")
        self.assertTrue(95 <= sum(len(linha.split()) for linha in guardado["linhas"]) <= 165)
        texto_completo = " ".join([*guardado["linhas"], guardado.get("legenda", "")])
        # Nenhum valor monetario, moeda, porcentagem ou medida fisica
        self.assertNotRegex(texto_completo, r"\u20ac|R\s?\$|\$|\beuros?\b|\breais?\b")
        self.assertNotRegex(texto_completo, r"\d+\s?%")
        self.assertNotRegex(
            texto_completo,
            r"\b\d+(?:[.,]\d+)?\s*(?:cm|mm|km|m|metros|cent[ií]metros|quil[oô]metros|polegadas|litros|ml|kg|quilos|gramas|graus)\b",
        )
        self.assertFalse(tem_numero_ou_medida(texto_completo))
        veredito = validar_conteudo(guardado, False)
        self.assertTrue(veredito["aprovado"], veredito["motivos"])
        # Contagens editoriais simples nao sao bloqueadas; dinheiro, percentual e medida sim
        self.assertFalse(tem_numero_ou_medida("Um T1 arrumado em 3 passos, com 2 tipos de caixas, demora minutos."))
        self.assertTrue(tem_numero_ou_medida("Isto custa 25 euros e ocupa 2 metros."))
        self.assertTrue(tem_numero_ou_medida("Desconto de 10%."))

    def test_imprime_erro_real_local_e_redige_segredo_em_todas_as_rondas(self):
        with tempfile.TemporaryDirectory() as nome:
            memoria = Path(nome) / "memoria"
            guioes = memoria / "guioes"
            guioes.mkdir(parents=True)
            dia = self.dia
            (memoria / "tarefas_hoje.json").write_text(json.dumps({
                "data": dia, "pilar": "casa", "formato": "dicas",
                "ideia": "Uma ideia simples", "com_afiliado": False,
            }), encoding="utf-8")
            with patch.object(ciclo, "MEM", memoria), patch.object(
                ciclo, "SITE", memoria.parent / "site"
            ), patch.object(ciclo.texto, "hoje", return_value=dia), patch.object(
                ciclo.controlo, "pausado", return_value=False
            ), patch.object(
                ciclo.roteirista, "gerar", side_effect=ValueError("JSON inválido junto de token-super-secreto")
            ), patch.dict(os.environ, {"GEMINI_API_KEY": "token-super-secreto"}), patch(
                "builtins.print"
            ) as imprimir:
                self.assertEqual(ciclo.main(), 1)
            mensagens = [str(chamada.args[0]) for chamada in imprimir.call_args_list]
            falhas = [mensagem for mensagem in mensagens if mensagem.startswith("Ronda ")]
            self.assertEqual(len(falhas), 3)
            self.assertTrue(all("Roteirista" in mensagem and "ValueError" in mensagem for mensagem in falhas))
            self.assertTrue(all("JSON inválido" in mensagem for mensagem in falhas))
            self.assertTrue(all("token-super-secreto" not in mensagem for mensagem in falhas))


if __name__ == "__main__":
    unittest.main()
