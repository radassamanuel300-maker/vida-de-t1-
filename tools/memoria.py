"""Acesso confinado à pasta memoria; PAUSA nunca pode ser removida por agentes."""

import json
import os
import re
from pathlib import Path
from datetime import datetime, timezone


RAIZ = Path(__file__).resolve().parents[1]
MEMORIA = (RAIZ / "memoria").resolve()
_FICHEIROS_PROTEGIDOS = {"estado.md", "modelos.json", "licoes.md"}
_PADROES_SEGREDO = (
    re.compile(r"AIza[0-9A-Za-z_-]{20,}"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{16,}"),
    re.compile(r"\bghp_[A-Za-z0-9]{20,}"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"\bnvapi-[A-Za-z0-9_-]{16,}"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}"),
)


def redigir_texto(texto):
    texto = str(texto)
    for nome in (
        "ALIEXPRESS_APP_KEY",
        "ALIEXPRESS_APP_SECRET",
        "ALIEXPRESS_TRACKING_ID",
        "GEMINI_API_KEY",
        "OPENROUTER_API_KEY",
        "NVIDIA_API_KEY",
        "BUFFER_API_KEY",
        "PEXELS_API_KEY",
    ):
        valor = os.environ.get(nome, "").strip()
        if valor:
            texto = texto.replace(valor, "[REDACTED]")
    for padrao in _PADROES_SEGREDO:
        texto = padrao.sub("[REDACTED]", texto)
    return texto


def _resolver(caminho):
    if not isinstance(caminho, str) or not caminho.strip():
        raise ValueError("Indica um caminho relativo dentro de memoria/.")
    relativo = Path(caminho.strip())
    if relativo.is_absolute() or ".." in relativo.parts:
        raise ValueError("O caminho tem de permanecer dentro de memoria/.")
    if relativo.parts and relativo.parts[0].lower() == "memoria":
        relativo = Path(*relativo.parts[1:])
    destino = (MEMORIA / relativo).resolve()
    try:
        destino.relative_to(MEMORIA)
    except ValueError as exc:
        raise ValueError("O caminho tem de permanecer dentro de memoria/.") from exc
    if destino == MEMORIA:
        raise ValueError("Indica um ficheiro dentro de memoria/.")
    return destino


def ler_memoria(caminho):
    destino = _resolver(caminho)
    if not destino.is_file():
        raise FileNotFoundError(f"Ficheiro de memória não encontrado: {destino.name}")
    return redigir_texto(destino.read_text(encoding="utf-8"))


def escrever_memoria(caminho, conteudo):
    destino = _resolver(caminho)
    if destino.name.lower() in _FICHEIROS_PROTEGIDOS:
        raise PermissionError("Este ficheiro de memória é protegido contra escrita por agentes.")
    if destino.name.lower() in {"pausa", "pausa.md"}:
        raise PermissionError("Só o dono pode alterar o interruptor memoria/PAUSA.")
    if not isinstance(conteudo, str):
        raise TypeError("O conteúdo tem de ser texto.")
    relativo = destino.relative_to(MEMORIA)
    if (
        relativo.parts[0].lower() == "guioes"
        and destino.suffix.lower() == ".json"
        and destino.is_file()
    ):
        existente = json.loads(destino.read_text(encoding="utf-8"))
        if isinstance(existente, dict) and existente.get("estado") == "aprovado":
            raise PermissionError("Um guião aprovado pela Conformidade não pode ser alterado por agentes.")
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(redigir_texto(conteudo), encoding="utf-8")
    return {"gravado": True, "ficheiro": destino.relative_to(MEMORIA).as_posix()}


def registar_licao(problema, tentou, funcionou, evitar):
    data = datetime.now(timezone.utc).date().isoformat()
    campos = [
        redigir_texto(str(valor).replace("\r", " ").replace("\n", " ").strip())[:240]
        for valor in (data, problema, tentou, funcionou, evitar)
    ]
    linha = "- " + " | ".join(campos) + "\n"
    destino = MEMORIA / "licoes.md"
    with destino.open("a", encoding="utf-8") as ficheiro:
        ficheiro.write(linha)
    return {"registada": True}


def estado_pausa():
    return {
        "pausado": (MEMORIA / "PAUSA").exists() or (MEMORIA / "PAUSA.md").exists()
    }
