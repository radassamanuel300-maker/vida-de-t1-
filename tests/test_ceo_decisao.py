import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from agentes.ceo import ceo


class CeoDecisaoTest(unittest.TestCase):
    def test_nova_decisao_permitida_se_run_anterior_do_dia_falhou(self):
        with tempfile.TemporaryDirectory() as nome:
            memoria = Path(nome)
            (memoria / "registo_diario.md").write_text(
                "| data | modelo | pilar | formato | produto | afiliado |\n|---|---|---|---|---|---|\n"
                "| 2026-12-10 | reserva | casa | dicas | - | nao |\n", encoding="utf-8")
            (memoria / "licoes.md").write_text(
                "- 2026-12-10: Falha na etapa CEO gerar: erro de teste.\n", encoding="utf-8")
            with patch.object(ceo, "MEM", memoria), patch.object(ceo, "SITE", memoria), patch.object(
                ceo.controlo, "pausado", return_value=False
            ), patch.object(ceo, "produtos", return_value=[]), patch.object(
                ceo, "pedir_ao_modelo", return_value=({"pilar": "dicas", "formato": "pergunta e resposta",
                    "ideia": "2 tipos de imigrantes", "com_afiliado": False}, "mock")
            ), patch.object(ceo, "registar") as registar, patch.object(
                ceo, "ultimos_registos", return_value=[{"data": "2026-12-10", "pilar": "casa", "formato": "dicas", "produto": "-", "afiliado": "nao"}]
            ), patch.object(ceo, "_data_utc", return_value=date(2026, 12, 10)), patch.object(
                ceo.controlo, "registar_sucesso"
            ):
                self.assertEqual(ceo._decidir(), 0)
            registar.assert_called_once()


if __name__ == "__main__":
    unittest.main()
