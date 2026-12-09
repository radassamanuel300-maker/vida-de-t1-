"""Compatibilidade de fallback: fundos escuros minimalistas, sem imagens generativas."""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
VIDEO_DIR = RAIZ / "site" / "videos"
LARGURA, ALTURA = 1080, 1920


def _id_guiao(guiao):
    identificador = str(guiao.get("id") or guiao.get("data") or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", identificador):
        raise ValueError("O guião precisa de um id seguro para os ficheiros visuais.")
    return identificador


def gerar_cenas_local(guiao, diretorio=None):
    from PIL import Image, ImageDraw

    identificador = _id_guiao(guiao)
    diretorio = Path(diretorio or VIDEO_DIR)
    diretorio.mkdir(parents=True, exist_ok=True)
    tons = ((14, 14, 16), (18, 17, 16), (16, 17, 19), (15, 15, 17))
    resultados = []
    for indice, tom in enumerate(tons, 1):
        destino = diretorio / f"{identificador}-cena-{indice}.jpg"
        imagem = Image.new("RGB", (LARGURA, ALTURA), tom)
        ImageDraw.Draw(imagem).rectangle((0, ALTURA - 18, LARGURA, ALTURA), fill=(34, 32, 27))
        imagem.save(destino, format="JPEG", quality=88)
        resultados.append({"caminho": str(destino), "origem": "fundo_escuro"})
    return {"cenas": resultados}


def gerar_cenas(guiao):
    """Compatibilidade: devolve só fundos escuros minimalistas."""
    return gerar_cenas_local(guiao)
