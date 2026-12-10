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
    texto = str(texto or "").strip().lstrip("\ufeff")
    texto = re.sub(r"(?im)^\s*```\s*(?:json)?\s*$", "", texto)
    decodificador = json.JSONDecoder()
    erros = []
    for inicio, caractere in enumerate(texto):
        if caractere != "{":
            continue
        try:
            valor, _fim = decodificador.raw_decode(texto[inicio:])
        except json.JSONDecodeError as erro:
            erros.append(erro)
            continue
        if isinstance(valor, dict):
            return valor
    if erros:
        erro = erros[-1]
        raise ValueError(
            f"JSON inválido na resposta (linha {erro.lineno}, coluna {erro.colno}): {erro.msg}"
        ) from erro
    raise ValueError("sem objeto JSON na resposta")


def skill(nome, padrao):
    try:
        return (RAIZ / "skills" / nome / "SKILL.md").read_text(encoding="utf-8")
    except OSError:
        return padrao


def contar_palavras(linhas):
    return sum(len(str(l).split()) for l in linhas)


def numeros(texto):
    return sorted(re.findall(r"\d+", texto or ""))
