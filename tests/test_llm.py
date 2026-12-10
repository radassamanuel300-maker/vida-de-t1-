import io
import os
import unittest
import urllib.error
from unittest.mock import patch

from agentes.comum import llm


class LlmTest(unittest.TestCase):
    def test_fallback_preserva_tool_calls_e_redige_credencial(self):
        config = {
            "ordem": ["primeiro", "reserva"],
            "fornecedores": {
                "primeiro": {
                    "url_base": "https://example.invalid/v1",
                    "chave": "PRIMEIRO_TESTE",
                    "modelos": ["modelo-a"],
                },
                "reserva": {
                    "url_base": "https://example.invalid/v1",
                    "chave": "RESERVA_TESTE",
                    "modelos": ["modelo-b"],
                },
            },
        }
        erro = urllib.error.HTTPError(
            "https://example.invalid",
            503,
            "indisponivel",
            {},
            io.BytesIO(b'{"error":"valor-teste"}'),
        )
        resposta = {
            "choices": [{
                "message": {
                    "content": None,
                    "tool_calls": [{
                        "id": "call-1",
                        "type": "function",
                        "function": {"name": "memoria_ler", "arguments": "{}"},
                    }],
                }
            }]
        }

        with patch.dict(
            os.environ,
            {"PRIMEIRO_TESTE": "valor-teste", "RESERVA_TESTE": "credencial-reserva"},
        ):
            with patch.object(llm, "_pedir", side_effect=[erro, resposta]):
                with self.assertLogs("agentes.comum.llm", level="WARNING") as logs:
                    mensagem, fornecedor_modelo = llm.completar_com_ferramentas(
                        [{"role": "user", "content": "teste"}],
                        [{"type": "function", "function": {"name": "memoria_ler"}}],
                        config=config,
                    )

        self.assertEqual(fornecedor_modelo, "reserva/modelo-b")
        self.assertEqual(mensagem["tool_calls"][0]["function"]["name"], "memoria_ler")
        self.assertNotIn("valor-teste", "\n".join(logs.output))

    def test_completar_mantem_resposta_de_texto(self):
        config = {
            "ordem": ["fornecedor"],
            "fornecedores": {
                "fornecedor": {
                    "url_base": "https://example.invalid/v1",
                    "chave": "CHAVE_TESTE",
                    "modelos": ["modelo"],
                }
            },
        }
        resposta = {"choices": [{"message": {"content": "  texto  "}}]}
        with patch.dict(os.environ, {"CHAVE_TESTE": "placeholder"}):
            with patch.object(llm, "_pedir", return_value=resposta):
                self.assertEqual(
                    llm.completar([{"role": "user", "content": "teste"}], config=config),
                    ("texto", "fornecedor/modelo"),
                )

    def test_max_tokens_nunca_fica_abaixo_de_2048(self):
        config = {
            "ordem": ["fornecedor"],
            "fornecedores": {
                "fornecedor": {
                    "url_base": "https://example.invalid/v1",
                    "chave": "CHAVE_TESTE",
                    "modelos": ["modelo"],
                }
            },
        }
        resposta = {"choices": [{"message": {"content": "resposta"}}]}
        with patch.dict(os.environ, {"CHAVE_TESTE": "placeholder"}), patch.object(
            llm, "_pedir", return_value=resposta
        ) as pedir:
            llm.completar([{"role": "user", "content": "teste"}], max_tokens=512, config=config)
        self.assertEqual(pedir.call_args.args[3]["max_tokens"], 2048)

    def test_pedido_com_ferramentas_define_tool_choice_auto(self):
        config = {
            "ordem": ["fornecedor"],
            "fornecedores": {"fornecedor": {
                "url_base": "https://example.invalid/v1",
                "chave": "CHAVE_TESTE", "modelos": ["modelo"],
            }},
        }
        resposta = {"choices": [{"message": {"content": "resposta"}}]}
        with patch.dict(os.environ, {"CHAVE_TESTE": "placeholder"}), patch.object(
            llm, "_pedir", return_value=resposta
        ) as pedir:
            llm.completar_com_ferramentas(
                [{"role": "user", "content": "teste"}],
                [{"type": "function", "function": {"name": "f"}}],
                config=config,
            )
        self.assertEqual(pedir.call_args.args[3]["tool_choice"], "auto")

    def test_normaliza_tool_call_legacy_e_argumentos_dict(self):
        resposta = {"function_call": {"name": "ferramenta", "arguments": {"ok": True}}}
        normalizada, chamadas = llm._normalizar_tool_calls(resposta)
        self.assertEqual(chamadas[0]["type"], "function")
        self.assertEqual(chamadas[0]["function"]["arguments"], '{"ok": true}')
        self.assertEqual(chamadas[0]["id"], "gemini-call-0")
        self.assertNotIn("function_call", normalizada)

    def test_schemas_gemini_removem_additional_properties_recursivamente(self):
        esquema = {"type": "object", "additionalProperties": False, "properties": {
            "dados": {"type": "object", "additionalProperties": False},
        }}
        self.assertEqual(llm._ferramentas_gemini(esquema), {
            "type": "object", "properties": {"dados": {"type": "object"}}
        })

    def test_ordem_configurada_tenta_gemini_primeiro(self):
        config = llm.carregar_config()
        self.assertEqual(config["ordem"], ["gemini", "openrouter", "nvidia"])

    def test_gemini_503_primeiro_tenta_segundo_gemini(self):
        """HTTP 503 no primeiro Gemini faz retry (2s, 4s) e cai para o segundo modelo Gemini."""
        config = {
            "ordem": ["gemini", "openrouter"],
            "fornecedores": {
                "gemini": {
                    "url_base": "https://generativelanguage.googleapis.com/v1beta/openai",
                    "chave": "GEMINI_TESTE",
                    "modelos": ["gemini-2.5-flash", "gemini-2.5-flash-lite"],
                },
                "openrouter": {
                    "url_base": "https://openrouter.ai/api/v1",
                    "chave": "OPENROUTER_TESTE",
                    "modelos": ["openrouter/free"],
                },
            },
        }
        resposta_ok = {"choices": [{"message": {"content": "texto do segundo modelo"}}]}
        chamadas = []

        def pedir_falso(metodo, url, chave, corpo, **kwargs):
            chamadas.append((metodo, url, corpo.get("model") if corpo else None))
            if corpo and corpo.get("model") == "gemini-2.5-flash":
                raise urllib.error.HTTPError(
                    "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
                    503, "high demand", {}, io.BytesIO(b'{"error":"high demand"}'),
                )
            return resposta_ok

        esperas = []
        with patch.dict(os.environ, {"GEMINI_TESTE": "chave-gemini", "OPENROUTER_TESTE": "chave-or"}):
            with patch.object(llm, "_pedir", side_effect=pedir_falso), patch.object(
                llm.time, "sleep", side_effect=esperas.append
            ):
                with self.assertLogs("agentes.comum.llm", level="WARNING") as logs:
                    texto, origem = llm.completar(
                        [{"role": "user", "content": "teste"}], config=config
                    )

        self.assertEqual(texto, "texto do segundo modelo")
        self.assertEqual(origem, "gemini/gemini-2.5-flash-lite")
        # Primeiro modelo: tentativa inicial + 2 retries (2s, 4s); depois o segundo Gemini responde
        modelos_chamados = [c[2] for c in chamadas]
        self.assertEqual(
            modelos_chamados,
            ["gemini-2.5-flash"] * 3 + ["gemini-2.5-flash-lite"],
        )
        self.assertEqual(esperas, [2, 4])
        # Logs devem avisar sobre retry e nao vazar a chave
        log_texto = "\n".join(logs.output)
        self.assertIn("503", log_texto)
        self.assertNotIn("chave-gemini", log_texto)
        self.assertNotIn("chave-or", log_texto)

    def test_conteudo_em_partes_de_texto_openai_e_normalizado(self):
        config = {
            "ordem": ["fornecedor"],
            "fornecedores": {
                "fornecedor": {
                    "url_base": "https://example.invalid/v1",
                    "chave": "CHAVE_TESTE",
                    "modelos": ["modelo"],
                }
            },
        }
        resposta = {"choices": [{"message": {"content": [
            {"type": "text", "text": "texto "}, {"type": "text", "text": "final"}
        ]}}]}
        with patch.dict(os.environ, {"CHAVE_TESTE": "placeholder"}), patch.object(
            llm, "_pedir", return_value=resposta
        ):
            self.assertEqual(
                llm.completar([{"role": "user", "content": "teste"}], config=config)[0],
                "texto final",
            )

    def test_tool_call_incompleta_e_descartada_antes_do_fallback(self):
        config = {
            "ordem": ["primeiro", "reserva"],
            "fornecedores": {
                nome: {
                    "url_base": "https://example.invalid/v1",
                    "chave": f"{nome.upper()}_TESTE",
                    "modelos": [f"modelo-{nome}"],
                }
                for nome in ("primeiro", "reserva")
            },
        }
        incompleta = {"choices": [{"message": {"content": None, "tool_calls": [{"id": "call-1"}]}}]}
        valida = {"choices": [{"message": {"content": None, "tool_calls": [{
            "id": "call-2", "function": {"name": "memoria_ler", "arguments": "{}"}
        }]}}]}
        variaveis = {"PRIMEIRO_TESTE": "primeiro-placeholder", "RESERVA_TESTE": "reserva-placeholder"}
        with patch.dict(os.environ, variaveis), patch.object(
            llm, "_pedir", side_effect=[incompleta, valida]
        ) as pedir, self.assertLogs("agentes.comum.llm", level="WARNING"):
            resposta, origem = llm.completar_com_ferramentas(
                [{"role": "user", "content": "teste"}],
                [{"type": "function", "function": {"name": "memoria_ler"}}],
                config=config,
            )
        self.assertEqual(pedir.call_count, 2)
        self.assertEqual(origem, "reserva/modelo-reserva")
        self.assertEqual(resposta["tool_calls"][0]["id"], "call-2")



if __name__ == "__main__":
    unittest.main()
