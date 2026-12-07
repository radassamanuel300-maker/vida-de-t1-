"""Controlo da empresa: interruptor de pausa e contagem de falhas seguidas.

- Pausa: se existir o ficheiro memoria/PAUSA (ou memoria/PAUSA.md), os agentes
  diarios nao fazem nada. Apagar o ficheiro retoma tudo.
- Falhas: memoria/falhas.json conta os DIAS seguidos em que o CEO nao conseguiu
  usar nenhum modelo. O fluxo diario abre uma Issue (e-mail ao dono) ao 2.o dia.
So biblioteca padrao. Nunca escreve chaves.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
MEM = RAIZ / "memoria"


def hoje():
    return datetime.now(timezone.utc).date().isoformat()


def pausado():
    return (MEM / "PAUSA").exists() or (MEM / "PAUSA.md").exists()


def _ler():
    try:
        return json.loads((MEM / "falhas.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"consecutivas": 0, "ultima": "", "motivo": ""}


def _gravar(dados):
    (MEM / "falhas.json").write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def consecutivas():
    return int(_ler().get("consecutivas", 0))


def registar_falha(motivo):
    d = _ler()
    if d.get("ultima") != hoje():  # varias tentativas no mesmo dia contam uma vez
        d["consecutivas"] = int(d.get("consecutivas", 0)) + 1
    d["ultima"] = hoje()
    d["motivo"] = str(motivo)[:300]
    _gravar(d)


def registar_sucesso():
    _gravar({"consecutivas": 0, "ultima": hoje(), "motivo": ""})


def aviso():
    """'SIM' no 2.o, 7.o e 14.o dia seguido com falha (evita e-mails repetidos)."""
    return "SIM" if consecutivas() in (2, 7, 14) else "NAO"


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "aviso":
        print(aviso())
