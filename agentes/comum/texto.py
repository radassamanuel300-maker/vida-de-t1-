"""Ajudas comuns dos agentes de texto. So biblioteca padrao. Nunca escreve chaves."""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
MEM = RAIZ / "memoria"
SITE = RAIZ / "site"


def hoje():
    return datetime.now(timezone.utc).date().isoformat()


def ler_json(caminho, padrao):
    try:
        return json.loads(Path(caminho).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return padrao


def gravar_json(caminho, dados):
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    Path(caminho).write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def extrair_json(texto):
    texto = re.sub(r"```(?:json)?", "", texto or "")
    ini, fim = texto.find("{"), texto.rfind("}")
    if ini < 0 or fim <= ini:
        raise ValueError("sem JSON na resposta")
    return json.loads(texto[ini:fim + 1])


def skill(nome, padrao):
    try:
        return (RAIZ / "skills" / nome / "SKILL.md").read_text(encoding="utf-8")
    except OSError:
        return padrao


def contar_palavras(linhas):
    return sum(len(str(l).split()) for l in linhas)


def numeros(texto):
    return sorted(re.findall(r"\d+", texto or ""))
