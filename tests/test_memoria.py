import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import memoria


class MemoriaTest(unittest.TestCase):
    def test_redige_pexels_secret_dos_registos(self):
        with patch.dict("os.environ", {"PEXELS_API_KEY": "mock-pexels-secret"}):
            self.assertEqual(memoria.redigir_texto("mock-pexels-secret"), "[REDACTED]")

    def test_agentes_nao_alteram_guiao_aprovado_pela_conformidade(self):
        with tempfile.TemporaryDirectory() as temporario:
            raiz = Path(temporario)
            guioes = raiz / "guioes"
            guioes.mkdir()
            (guioes / "hoje.json").write_text(
                json.dumps({"estado": "aprovado"}),
                encoding="utf-8",
            )
            with patch.object(memoria, "MEMORIA", raiz):
                with self.assertRaises(PermissionError):
                    memoria.escrever_memoria("guioes/hoje.json", "{}")


if __name__ == "__main__":
    unittest.main()
