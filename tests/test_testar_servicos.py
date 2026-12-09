import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import testar_servicos
from tools import buffer


class _Resposta:
    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode()


class TestarServicosTest(unittest.TestCase):
    def _configurar(self, raiz):
        (raiz / "memoria").mkdir()
        cfg = {
            "ordem": ["openrouter", "gemini"],
            "fornecedores": {
                "openrouter": {
                    "url_base": "https://openrouter.example/v1",
                    "chave": "OPENROUTER_API_KEY",
                    "modelos": ["falha", "reserva"],
                },
                "gemini": {
                    "url_base": "https://gemini.example/v1",
                    "chave": "GEMINI_API_KEY",
                    "modelos": ["principal"],
                },
            },
        }
        (raiz / "memoria" / "modelos.json").write_text(json.dumps(cfg), encoding="utf-8")

    def test_timeout_parcial_nao_falha_se_cada_fornecedor_tiver_modelo_ok(self):
        with tempfile.TemporaryDirectory() as nome:
            raiz = Path(nome)
            self._configurar(raiz)

            def responder(request, timeout):
                corpo = json.loads(request.data)
                self.assertGreaterEqual(timeout, 45)
                if corpo["model"] == "falha":
                    raise TimeoutError("mock timeout")
                return _Resposta()

            with patch.object(testar_servicos, "RAIZ", raiz), patch.dict(
                "os.environ",
                {"OPENROUTER_API_KEY": "mock-openrouter", "GEMINI_API_KEY": "mock-gemini"},
                clear=True,
            ), patch.object(
                testar_servicos.urllib.request, "urlopen", side_effect=responder
            ), patch.object(
                buffer, "listar_canais", return_value=[]
            ), patch("builtins.print"):
                self.assertEqual(testar_servicos.main(), 0)

    def test_falha_se_fornecedor_nao_tiver_modelo_ok_ou_buffer_falhar(self):
        with tempfile.TemporaryDirectory() as nome:
            raiz = Path(nome)
            self._configurar(raiz)
            with patch.object(testar_servicos, "RAIZ", raiz), patch.dict(
                "os.environ",
                {"OPENROUTER_API_KEY": "mock-openrouter", "GEMINI_API_KEY": "mock-gemini"},
                clear=True,
            ), patch.object(
                testar_servicos.urllib.request, "urlopen", side_effect=TimeoutError("mock timeout")
            ), patch.object(
                buffer, "listar_canais", return_value=[]
            ), patch("builtins.print"):
                self.assertEqual(testar_servicos.main(), 1)

            def responder(_request, _timeout):
                return _Resposta()

            with patch.object(testar_servicos, "RAIZ", raiz), patch.dict(
                "os.environ",
                {"OPENROUTER_API_KEY": "mock-openrouter", "GEMINI_API_KEY": "mock-gemini"},
                clear=True,
            ), patch.object(
                testar_servicos.urllib.request, "urlopen", side_effect=responder
            ), patch.object(
                buffer, "listar_canais", side_effect=RuntimeError("Buffer indisponível")
            ), patch("builtins.print"):
                self.assertEqual(testar_servicos.main(), 1)


if __name__ == "__main__":
    unittest.main()
