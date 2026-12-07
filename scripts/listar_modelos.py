"""Lista os modelos que cada fornecedor oferece AGORA (so os nomes publicos).
Usa agentes/comum/llm.py (descobrir_modelos). Chaves vem dos Secrets; nunca sao escritas no log."""
import os
import sys
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agentes.comum import llm  # noqa: E402

MAX = 150


def limpar(texto):
    for v in ("GEMINI_API_KEY", "OPENROUTER_API_KEY", "NVIDIA_API_KEY"):
        k = os.environ.get(v, "")
        if k:
            texto = texto.replace(k, "***")
    return texto


def main():
    cfg = llm.carregar_config()
    for nome, forn in cfg["fornecedores"].items():
        print(f"== {nome} (modelos configurados: {', '.join(forn['modelos'])})")
        try:
            ids = llm.descobrir_modelos(nome, cfg)
        except urllib.error.HTTPError as e:
            corpo = limpar(e.read().decode("utf-8", "replace"))[:300]
            print(f"- ERRO HTTP {e.code}: {corpo}")
            continue
        except Exception as e:  # noqa: BLE001
            print(f"- ERRO: {limpar(repr(e))[:300]}")
            continue
        if nome == "openrouter":  # centenas: so os gratis
            ids = [i for i in ids if i.endswith(":free") or i == "openrouter/free"]
        elif nome == "gemini":
            ids = [i.replace("models/", "") for i in ids if "gemini" in i.lower()]
        print(f"- {len(ids)} modelos" + (f" (mostro {MAX})" if len(ids) > MAX else ""))
        for i in sorted(ids)[:MAX]:
            print(f"  {i}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
