"""Operações locais de manutenção de produtos e registo diário."""

import json
from datetime import datetime, timezone
from pathlib import Path

from tools.memoria import redigir_texto


RAIZ = Path(__file__).resolve().parents[1]
PRODUTOS = RAIZ / "site" / "produtos.json"
REGISTO = RAIZ / "memoria" / "registo_diario.md"


def atualizar_produtos(produtos):
    if not isinstance(produtos, list):
        raise TypeError("A lista de produtos tem de ser uma lista.")
    for produto in produtos:
        if not isinstance(produto, dict):
            raise TypeError("Cada produto tem de ser um objeto.")
        link = str(produto.get("link_afiliado") or "")
        if not link.startswith("https://"):
            raise ValueError("Cada produto precisa de um link HTTPS devolvido pela API.")
        if "preco" in produto or "price" in produto:
            raise ValueError("Não são guardados preços.")
    PRODUTOS.write_text(
        json.dumps(produtos, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return {"atualizados": len(produtos)}


def registar_diario(evento, resultado):
    data = datetime.now(timezone.utc).date().isoformat()
    campos = [
        redigir_texto(str(valor)).replace("\r", " ").replace("\n", " ").replace("|", "/")[:240]
        for valor in (data, evento, resultado)
    ]
    if not REGISTO.exists():
        REGISTO.write_text("| data | evento | resultado |\n|---|---|---|\n", encoding="utf-8")
    with REGISTO.open("a", encoding="utf-8") as ficheiro:
        ficheiro.write("| " + " | ".join(campos) + " |\n")
    return {"registado": True, "data": data}
