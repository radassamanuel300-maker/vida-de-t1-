import unittest
from unittest.mock import patch

from agentes.comum import motor


class MotorTest(unittest.TestCase):
    def test_skill_e_carregada_por_cargo_normalizado(self):
        self.assertIn("Roteirista", motor.carregar_skill("Roteirista"))

    def test_pause_impede_modelo_e_tools(self):
        with patch.object(motor.controlo, "pausado", return_value=True):
            with self.assertRaisesRegex(RuntimeError, "PAUSA"):
                motor.executar_agente("roteirista", [{"role": "user", "content": "teste"}])

    def test_permissao_e_revalidada_quando_modelo_inventa_tool_call(self):
        chamada = {
            "id": "call-1",
            "type": "function",
            "function": {
                "name": "buffer_publicar_aprovado",
                "arguments": "{}",
            },
        }
        respostas = [
            {"content": None, "tool_calls": [chamada]},
            {"content": "Não posso publicar.", "tool_calls": []},
        ]
        mensagens_modelo = []

        def responder(mensagens, *_args, **_kwargs):
            _ = (_args, _kwargs)
            mensagens_modelo.append(list(mensagens))
            return respostas.pop(0), "teste/modelo"

        with patch.object(motor.controlo, "pausado", return_value=False):
            with patch.object(motor.llm, "completar_com_ferramentas", side_effect=responder):
                texto, modelo = motor.executar_agente(
                    "roteirista",
                    [{"role": "user", "content": "prepara um guião"}],
                )

        self.assertEqual(texto, "Não posso publicar.")
        self.assertEqual(modelo, "teste/modelo")
        resultado_tool = mensagens_modelo[1][-1]["content"]
        self.assertIn('"ok": false', resultado_tool)
        self.assertIn("não tem permissão", resultado_tool)


if __name__ == "__main__":
    unittest.main()
