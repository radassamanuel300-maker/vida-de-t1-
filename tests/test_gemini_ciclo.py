import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agentes.comum import llm
from agentes.conteudo import ciclo
from tests.conteudo_ficticio import LINHAS_LONGAS
from tools import memoria


class GeminiCicloTest(unittest.TestCase):
    def test_markdown_tool_call_e_geracao_completa_de_quatro_blocos(self):
        with tempfile.TemporaryDirectory() as nome:
            raiz = Path(nome)
            mem = raiz / "memoria"
            (mem / "guioes").mkdir(parents=True)
            (mem / "voz.md").write_text("voz de teste", encoding="utf-8")
            dia = "2026-12-10"
            (mem / "tarefas_hoje.json").write_text(json.dumps({
                "data": dia,
                "pilar": "casa pequena",
                "formato": "conselho pratico",
                "ideia": "Organizar o espaco sem inventar medidas.",
                "produto_id": None,
                "com_afiliado": False,
                "hora_publicacao": "18:00",
            }), encoding="utf-8")
            produto_texto = {
                "titulo": "Dicas para um T1 mais organizado",
                "gancho": LINHAS_LONGAS[0],
                "linhas": LINHAS_LONGAS,
                "legenda": "Segue a página para mais ideias.",
                "hashtags": ["#vidadet1", "#casa"],
            }
            humanizado = {
                "linhas": LINHAS_LONGAS,
                "legenda": "Segue a página para mais ideias.",
                "alteracoes": ["Ritmo mais natural."],
            }
            respostas = []
            pedido_tool = {"choices": [{"finish_reason": "tool_calls", "message": {
                "content": None,
                "tool_calls": [{
                    "type": "function",
                    "function": {"name": "memoria_ler", "arguments": {"caminho": "voz.md"}},
                }],
            }}]}

            def pedir(_metodo, _url, _chave, body, **_kwargs):
                sistema = " ".join(
                    str(item.get("content") or "")
                    for item in body["messages"]
                    if item.get("role") == "system"
                ).casefold()
                respostas.append((sistema, body))
                if "roteirista" in sistema and not any("tool_calls" in m for m in body["messages"]):
                    return pedido_tool
                if "roteirista" in sistema:
                    payload = produto_texto
                elif "humanizador" in sistema:
                    payload = humanizado
                elif "conformidade" in sistema:
                    payload = {"aprovado": True, "motivos": []}
                else:
                    raise AssertionError("Etapa de agente não reconhecida")
                return {"choices": [{"finish_reason": "stop", "message": {
                    "content": "Resposta do Gemini:\n```JSON\n" + json.dumps(payload, ensure_ascii=False) + "\n```",
                    "tool_calls": [],
                }}]}

            with patch.object(ciclo, "MEM", mem), patch.object(
                ciclo, "SITE", raiz / "site"
            ), patch.object(ciclo.texto, "MEM", mem), patch.object(
                ciclo.texto, "SITE", raiz / "site"
            ), patch.object(ciclo.texto, "hoje", return_value=dia), patch.object(
                ciclo.controlo, "pausado", return_value=False
            ), patch.object(memoria, "MEMORIA", mem), patch.dict(
                os.environ, {"GEMINI_API_KEY": "mock-gemini-key"}
            ), patch.object(llm, "_pedir", side_effect=pedir), patch("builtins.print"):
                self.assertEqual(ciclo.main(), 0)

            guardado = json.loads((mem / "guioes" / f"{dia}.json").read_text(encoding="utf-8"))
            self.assertEqual(guardado["estado"], "aprovado")
            self.assertEqual(len(guardado["linhas"]), 4)
            self.assertTrue(110 <= sum(len(line.split()) for line in guardado["linhas"]) <= 165)
            self.assertTrue(any(
                any("tool_calls" in message for message in body["messages"])
                for _system, body in respostas
            ))
            self.assertTrue(all(
                body.get("tool_choice") == "auto"
                for _system, body in respostas if "tools" in body
            ))
            gemini_esquemas = [
                body["tools"] for _system, body in respostas if "tools" in body
            ]
            self.assertTrue(gemini_esquemas)
            self.assertNotIn("additionalProperties", json.dumps(gemini_esquemas))


if __name__ == "__main__":
    unittest.main()
