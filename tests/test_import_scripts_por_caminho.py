import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]


class ImportScriptsPorCaminhoTest(unittest.TestCase):
    def test_testar_servicos_adiciona_raiz_antes_de_importar_tools(self):
        script = RAIZ / "scripts" / "testar_servicos.py"
        codigo = (
            "import runpy, sys; "
            "runpy.run_path(sys.argv[1]); "
            "assert sys.path[0] == sys.argv[2], sys.path[:3]; "
            "import tools.buffer"
        )
        with tempfile.TemporaryDirectory() as cwd:
            resultado = subprocess.run(
                [sys.executable, "-c", codigo, str(script), str(RAIZ)],
                cwd=cwd,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(
            resultado.returncode,
            0,
            f"stdout:\n{resultado.stdout}\nstderr:\n{resultado.stderr}",
        )


if __name__ == "__main__":
    unittest.main()
