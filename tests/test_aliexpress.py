import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import call, patch

from tools import aliexpress


class AliExpressTest(unittest.TestCase):
    def test_detalhes_sao_consultados_antes_dos_links(self):
        ordem = []
        with tempfile.TemporaryDirectory() as temporario:
            pasta = Path(temporario)

            def gravar_produtos(produtos):
                (pasta / "produtos.json").write_text(
                    json.dumps(produtos, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
                return {"atualizados": len(produtos)}

            def obter_detalhes(*args):
                _ = args
                ordem.append("detalhes")
                return {}

            def obter_links(*args):
                _ = args
                ordem.append("links")
                return {"123": "https://example.invalid"}

            with patch.object(aliexpress, "ler_segredos", return_value={
                "ALIEXPRESS_APP_KEY": "placeholder",
                "ALIEXPRESS_APP_SECRET": "placeholder",
                "ALIEXPRESS_TRACKING_ID": "placeholder",
            }), patch.object(aliexpress, "ler_entrada", return_value={
                "123": {"id": "123", "categoria": "Casa", "destaque": False},
            }), patch.object(aliexpress, "ler_produtos_existentes", return_value={}), \
                patch.object(aliexpress, "ler_detalhes", side_effect=obter_detalhes), \
                patch.object(aliexpress, "gerar_links", side_effect=obter_links), \
                patch.object(aliexpress, "contar_encomendas", return_value=0), \
                patch.object(aliexpress, "SAIDA", pasta / "produtos.json"), \
                patch.object(aliexpress, "LOG", pasta / "teste_api.md"), \
                patch("tools.sistema.atualizar_produtos", side_effect=gravar_produtos), \
                contextlib.redirect_stdout(io.StringIO()):
                resultado = aliexpress.main()

            self.assertEqual(resultado, 0)
            self.assertEqual(ordem, ["detalhes", "links"])
            dados = json.loads((pasta / "produtos.json").read_text(encoding="utf-8"))
            self.assertIsNone(dados[0]["descricao"])

    def test_api_call_limit_tenta_no_maximo_quatro_vezes(self):
        limite = {"error_response": {"code": "ApiCallLimit"}}
        sucesso = {"ok": True}

        class Resposta:
            def __init__(self, dados):
                self.dados = json.dumps(dados).encode("utf-8")

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                _ = _args
                return False

            def read(self):
                return self.dados

        respostas = [Resposta(limite) for _ in range(3)] + [Resposta(sucesso)]
        with patch.object(aliexpress, "esperar_intervalo_api"), \
                patch.object(aliexpress.time, "sleep") as dormir, \
                patch.object(aliexpress.urllib.request, "urlopen", side_effect=respostas) as urlopen:
            resultado = aliexpress.chamar(
                "aliexpress.affiliate.link.generate",
                {},
                {
                    "ALIEXPRESS_APP_KEY": "placeholder",
                    "ALIEXPRESS_APP_SECRET": "placeholder",
                    "ALIEXPRESS_TRACKING_ID": "placeholder",
                },
            )

        self.assertEqual(resultado, sucesso)
        self.assertEqual(urlopen.call_count, 4)
        self.assertEqual(dormir.call_args_list, [call(10)] * 3)


if __name__ == "__main__":
    unittest.main()
