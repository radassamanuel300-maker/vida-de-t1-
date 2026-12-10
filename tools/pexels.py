"""Pesquisa e descarrega clips Pexels; reserva local escura quando indisponível."""

import io
import json
import os
import re
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

VIDEO_DIR = Path(tempfile.gettempdir()) / "vida-de-t1-pexels"
VIDEO_SEARCH = "https://api.pexels.com/v1/videos/search"
PHOTO_SEARCH = "https://api.pexels.com/v1/search"
LARGURA, ALTURA = 1080, 1920


def _id_guiao(guiao):
    identificador = str(guiao.get("id") or guiao.get("data") or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", identificador):
        raise ValueError("O guião não tem um identificador seguro para os clips.")
    return identificador


def _query(batida, indice):
    texto = " ".join(str(x) for x in batida.get("fala", [])).casefold()
    if any(palavra in texto for palavra in ("cozinha", "refeição", "fogão")):
        return "small apartment kitchen cooking"
    if any(palavra in texto for palavra in ("arrum", "organiza", "prateleira", "arruma")):
        return "small apartment organization storage"
    if any(palavra in texto for palavra in ("loja", "essenciais", "catálogo", "artigo")):
        return "home essentials small apartment"
    consultas = (
        "person moving into a small apartment",
        "small apartment living room natural light",
        "home essentials small apartment organization",
        "cozy small apartment interior",
    )
    return consultas[indice]


def _json_request(url, chave, parametros):
    pedido = urllib.request.Request(
        url + "?" + urllib.parse.urlencode(parametros),
        headers={"Authorization": chave, "Accept": "application/json"},
    )
    with urllib.request.urlopen(pedido, timeout=30) as resposta:
        return json.loads(resposta.read().decode("utf-8"))


def _bytes(url):
    parsed = urllib.parse.urlparse(str(url))
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("Pexels devolveu um URL de media inválido.")
    pedido = urllib.request.Request(str(url), headers={"Accept": "video/*,image/*"})
    with urllib.request.urlopen(pedido, timeout=60) as resposta:
        dados = resposta.read()
    if not dados:
        raise ValueError("Pexels devolveu media vazia.")
    return dados


def _escolher_video(video):
    ficheiros = video.get("video_files") or []
    adequados = [
        f for f in ficheiros
        if isinstance(f, dict) and f.get("link")
        and int(f.get("height") or 0) > int(f.get("width") or 0)
        and (
            "mp4" in str(f.get("file_type") or "").casefold()
            or urllib.parse.urlparse(str(f.get("link"))).path.casefold().endswith(".mp4")
        )
    ]
    hd_leves = [
        f for f in adequados
        if 720 <= int(f.get("width") or 0) <= 1080
        and int(f.get("height") or 0) <= 1920
    ]
    if hd_leves:
        return min(
            hd_leves,
            key=lambda f: (
                int(f.get("file_size") or 0) or float("inf"),
                abs(int(f.get("width") or 0) - 720),
            ),
        )
    suficientemente_grandes = [f for f in adequados if int(f.get("height") or 0) >= 1080]
    return min(suficientemente_grandes, key=lambda f: int(f.get("height") or 0), default=None) or max(
        adequados, key=lambda f: int(f.get("height") or 0), default=None
    )


def _escuro(destino, indice):
    from PIL import Image, ImageDraw

    tons = ((14, 14, 16), (18, 17, 16), (16, 17, 19), (15, 15, 17))
    imagem = Image.new("RGB", (LARGURA, ALTURA), tons[indice % len(tons)])
    ImageDraw.Draw(imagem).rectangle((0, ALTURA - 18, LARGURA, ALTURA), fill=(34, 32, 27))
    imagem.save(destino, format="JPEG", quality=88)


def _guardar_imagem(conteudo, destino):
    from PIL import Image, ImageOps

    with Image.open(io.BytesIO(conteudo)) as imagem:
        imagem = ImageOps.fit(imagem.convert("RGB"), (LARGURA, ALTURA), method=Image.Resampling.LANCZOS)
        imagem.save(destino, format="JPEG", quality=90)


def descarregar_clipes(guiao, diretorio=None):
    """Obtém quatro clips verticais; devolve paths e créditos sem expor a chave."""
    if not isinstance(guiao, dict) or not isinstance(guiao.get("storyboard"), dict):
        raise ValueError("O guião precisa de storyboard aprovado.")
    batidas = guiao["storyboard"].get("batidas")
    if not isinstance(batidas, list) or len(batidas) != 4:
        raise ValueError("O storyboard precisa de quatro blocos.")
    identificador = _id_guiao(guiao)
    diretorio = Path(diretorio or VIDEO_DIR)
    diretorio.mkdir(parents=True, exist_ok=True)
    # A cache contém apenas media descartável desta ferramenta; cada run volta a descarregar.
    for antigo in diretorio.iterdir():
        if antigo.is_file() and re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}-pexels-[1-4]\.(?:mp4|jpe?g|png)",
            antigo.name,
            flags=re.IGNORECASE,
        ):
            antigo.unlink()
    chave = os.environ.get("PEXELS_API_KEY", "").strip()
    clips, creditos = [], []
    for indice, batida in enumerate(batidas):
        destino = diretorio / f"{identificador}-pexels-{indice + 1}"
        try:
            if not chave:
                raise RuntimeError("Pexels indisponível.")
            try:
                dados = _json_request(VIDEO_SEARCH, chave, {
                    "query": _query(batida, indice),
                    "orientation": "portrait",
                    "per_page": 10,
                    "locale": "en-US",
                })
            except Exception:
                dados = {}
            videos = dados.get("videos") or []
            escolha = next(((video, _escolher_video(video)) for video in videos
                            if isinstance(video, dict) and _escolher_video(video)), None)
            if escolha is None:
                reserva = _json_request(PHOTO_SEARCH, chave, {
                    "query": _query(batida, indice), "orientation": "portrait", "per_page": 5,
                })
                fotos = reserva.get("photos") or []
                foto = next((f for f in fotos if isinstance(f, dict) and (
                    f.get("src", {}).get("large2x") or f.get("src", {}).get("original")
                )), None)
                if foto:
                    caminho = destino.with_suffix(".jpg")
                    _guardar_imagem(_bytes(foto["src"].get("large2x") or foto["src"].get("original")), caminho)
                    autor = str(foto.get("photographer") or "Fotógrafo Pexels")
                    pagina = str(foto.get("url") or "https://www.pexels.com/")
                    credito = {"autor": autor, "url": pagina, "tipo": "fotografia"}
                    clips.append({"path": str(caminho), "tipo": "imagem"})
                    creditos.append(credito)
                    continue
                raise RuntimeError("Pexels sem resultados verticais.")
            video, ficheiro = escolha
            caminho = destino.with_suffix(".mp4")
            caminho.write_bytes(_bytes(ficheiro["link"]))
            autor_obj = video.get("user") if isinstance(video.get("user"), dict) else {}
            credito = {
                "autor": str(autor_obj.get("name") or "Criador Pexels"),
                "url": str(autor_obj.get("url") or video.get("url") or "https://www.pexels.com/videos/"),
                "tipo": "vídeo",
            }
            clips.append({"path": str(caminho), "tipo": "video"})
            creditos.append(credito)
        except Exception:
            caminho = destino.with_suffix(".jpg")
            _escuro(caminho, indice)
            clips.append({"path": str(caminho), "tipo": "fallback_escuro"})
    return {"clipes": clips, "creditos": creditos}


def incorporar_resultado(guiao, resultado):
    atualizado = dict(guiao)
    atualizado["clipes_pexels"] = resultado.get("clipes", [])
    creditos = resultado.get("creditos", [])
    atualizado["creditos_pexels"] = creditos
    legenda = str(atualizado.get("legenda") or "")
    legenda = re.sub(
        r"(?im)^\s*Conteúdo audiovisual fornecido por Pexels[^\n]*(?:\n|$)",
        "",
        legenda,
    ).strip()
    if creditos:
        autores = list(dict.fromkeys(str(item.get("autor") or "Criador Pexels") for item in creditos))
        linha = "Conteúdo audiovisual fornecido por Pexels (https://www.pexels.com/). Créditos: " + ", ".join(autores) + "."
        legenda = (legenda + "\n\n" + linha).strip()
    atualizado["legenda"] = legenda
    return atualizado
