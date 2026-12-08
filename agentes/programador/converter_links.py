#!/usr/bin/env python3
"""Compatibilidade da entrada antiga; a implementação vive em tools.aliexpress."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools import executar_tool


def main():
    resultado = executar_tool("programador", "aliexpress_converter", {})
    return resultado["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
