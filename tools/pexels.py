"""Cascata de media gratuita, sem dependencias alem da biblioteca padrao."""

import json
import os
import re
import shutil
import subprocess
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path


VIDEO_DIR = Path(tempfile.gettempdir()) / "vida-de-t1-media"
USER_AGENT = "VidaDeT1/1.0 (https://github.com/radassamanuel300-maker/vida-de-t1-/)"
COVERR_API = "https://api.coverr.co/videos"
PIXABAY_VIDEO_API = "https://pixabay.com/api/videos/"
PIXABAY_IMAGE_API = "https://pixabay.com/api/"
UNSPLASH_API = "https://api.unsplash.com/search/photos"
PEXELS_VIDEO_API = "https://api.pexels.com/v1/videos/search"
PEXELS_IMAGE_API = "https://api.pexels.com/v1/search"
OPENVERSE_API = "https://api.openverse.org/v1/images/"
WIKIMEDIA_API = "https://commons.wikimedia.org/w/api.php"
QUERIES = (
    ("small apartment", "moving boxes"),
    ("tiny kitchen", "home cooking"),
    ("home essentials", "small storage"),
    ("Lisbon street", "cozy apartment"),
)
_IMAGE_SIGNATURES = {"jpg": b"\xff\xd8\xff", "png": b"\x89PNG\r\n\x1a\n"}
# Ruido/anuncios/detritos de qualquer fonte: fones black friday, liquidificador, roteador, barril...
BLACKLIST_TITULOS = (
    "earbud", "earbuds", "fone", "headphone", "headphones", "airpod",
    "sale", "black friday", "blackfriday", "promo", "promocao", "promoção",
    "discount", "desconto", "oferta", "liquidificador", "blender", "smoothie",
    "roteador", "router", "barril", "barrel", "dirt", "sujeira",
    "screenshot", "printscreen", "captura de tela", "template", "mockup",
    "poster", "anuncio", "anúncio", "banner",
)
_USED_MEDIA = set()


def _safe_id(guiao):
    value = str(guiao.get("id") or guiao.get("data") or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", value):
        raise ValueError("O guiao nao tem um identificador seguro para media.")
    return value


def _json_request(url, params, headers=None, timeout=25):
    query = urllib.parse.urlencode(params, doseq=True)
    separator = "&" if "?" in url else "?"
    request = urllib.request.Request(
        url + (separator + query if query else ""),
        headers={"User-Agent": USER_AGENT, "Accept": "application/json", **(headers or {})},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _download(url, destino, max_bytes=80_000_000):
    parsed = urllib.parse.urlparse(str(url))
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("O fornecedor devolveu um URL de media invalido.")
    request = urllib.request.Request(
        str(url), headers={"User-Agent": USER_AGENT, "Accept": "video/mp4,video/webm,image/jpeg,image/png,*/*"}
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read(max_bytes + 1)
    if not data or len(data) > max_bytes:
        raise ValueError("Media vazia ou maior do que o limite permitido.")
    if data.startswith(_IMAGE_SIGNATURES["jpg"]):
        ext, kind = ".jpg", "image"
    elif data.startswith(_IMAGE_SIGNATURES["png"]):
        ext, kind = ".png", "image"
    elif len(data) > 12 and data[4:8] == b"ftyp":
        ext, kind = ".mp4", "video"
    elif data.startswith(b"\x1aE\xdf\xa3"):
        ext, kind = ".webm", "video"
    else:
        raise ValueError("O ficheiro descarregado nao e MP4, WebM, JPG ou PNG valido.")
    destino = Path(destino).with_suffix(ext)
    destino.write_bytes(data)
    if kind == "image":
        try:
            from PIL import Image, ImageOps

            with Image.open(destino) as original:
                original.load()
                rgb = ImageOps.exif_transpose(original).convert("RGB")
                normalized = ImageOps.fit(rgb, (1080, 1920), method=Image.Resampling.LANCZOS)
                normalized_path = destino.with_suffix(".jpg")
                normalized.save(normalized_path, format="JPEG", quality=88, optimize=True)
            if normalized_path != destino:
                destino.unlink(missing_ok=True)
            destino = normalized_path
        except Exception as exc:
            destino.unlink(missing_ok=True)
            raise ValueError("A imagem nao pode ser normalizada para RGB 1080x1920.") from exc
    else:
        ffprobe = shutil.which("ffprobe")
        if ffprobe:
            try:
                probe = subprocess.run(
                    [ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries",
                     "stream=codec_name,width,height", "-of", "json", str(destino)],
                    check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    text=True, timeout=20,
                )
                streams = json.loads(probe.stdout or "{}").get("streams", [])
                if not streams or int(streams[0].get("width") or 0) < 1 or int(streams[0].get("height") or 0) < 1:
                    raise ValueError("Video stream ausente ou sem dimensoes.")
            except (OSError, subprocess.SubprocessError) as exc:
                destino.unlink(missing_ok=True)
                raise ValueError("O video transferido nao e descodificavel pelo ffprobe.") from exc
            except (TypeError, ValueError) as exc:
                destino.unlink(missing_ok=True)
                raise ValueError("O video transferido nao tem um stream visual valido.") from exc
    return destino, kind


def _titulo_bloqueado(title):
    texto = str(title or "").casefold()
    return any(termo in texto for termo in BLACKLIST_TITULOS)


def _candidate(identity, media_url, source_url, provider, title, author="", width=0, height=0,
               kind="video", min_resolution=0):
    if _titulo_bloqueado(title):
        return None
    if not media_url or not str(media_url).startswith("https://"):
        return None
    if kind == "image" and max(int(width or 0), int(height or 0)) < max(540, min_resolution):
        return None
    if kind == "video" and (width or height) and max(int(width or 0), int(height or 0)) < max(540, min_resolution):
        return None
    return {
        "id": str(identity or media_url), "url": str(media_url),
        "source_url": str(source_url or media_url), "provider": provider,
        "title": str(title or provider), "author": str(author or ""),
        "width": int(width or 0), "height": int(height or 0), "kind": kind,
    }


def _coverr(query, api_key):
    payload = _json_request(COVERR_API, {
        "query": query, "urls": "true", "filter": "is_premium:false,is_ai_generated:false", "page_size": 20,
    }, {"x-api-key": api_key})
    hits = payload.get("hits", []) if isinstance(payload, dict) else []
    result = []
    for item in hits:
        urls = item.get("urls") or {}
        result.append(_candidate(
            item.get("id"), urls.get("mp4_download") or urls.get("mp4"),
            "https://coverr.co/videos/" + str(item.get("id", "")), "Coverr",
            item.get("title"), width=item.get("max_width"), height=item.get("max_height"),
            kind="video",
        ))
        if result[-1]:
            result[-1]["license"] = item.get("license")
            result[-1]["license_url"] = item.get("license_url")
            result[-1]["license_version"] = item.get("license_version")
    return [item for item in result if item]


def _pixabay(query, api_key):
    result = []
    videos = _json_request(PIXABAY_VIDEO_API, {
        "key": api_key, "q": query, "per_page": 30, "safesearch": "true",
    })
    for item in videos.get("hits", []):
        renditions = item.get("videos") or {}
        choices = sorted(renditions.values(), key=lambda x: int(x.get("size") or 10**12))
        selected = next((v for v in choices if v.get("url") and max(int(v.get("width") or 0), int(v.get("height") or 0)) >= 540), None)
        if selected:
            result.append(_candidate(
                item.get("id"), selected.get("url"), item.get("pageURL"), "Pixabay",
                item.get("tags"), item.get("user"), selected.get("width"), selected.get("height"), "video",
            ))
    images = _json_request(PIXABAY_IMAGE_API, {
        "key": api_key, "q": query, "image_type": "photo", "orientation": "vertical",
        "per_page": 30, "safesearch": "true",
    })
    for item in images.get("hits", []):
        result.append(_candidate(
            item.get("id"), item.get("largeImageURL") or item.get("webformatURL"),
            item.get("pageURL"), "Pixabay", item.get("tags"), item.get("user"),
            item.get("imageWidth"), item.get("imageHeight"), "image",
        ))
    return [item for item in result if item]


def _unsplash(query, api_key):
    payload = _json_request(UNSPLASH_API, {
        "query": query, "per_page": 30, "orientation": "portrait", "content_filter": "high",
    }, {"Authorization": "Client-ID " + api_key})
    result = []
    for item in payload.get("results", []):
        urls = item.get("urls") or {}
        raw = urls.get("raw") or urls.get("regular") or ""
        if raw:
            separator = "&" if "?" in raw else "?"
            raw += separator + "w=1200&fm=jpg&q=85"
        links = item.get("links") or {}
        result.append(_candidate(
            item.get("id"), raw, item.get("links", {}).get("html"), "Unsplash",
            item.get("alt_description") or item.get("description"),
            (item.get("user") or {}).get("name"), item.get("width"), item.get("height"), "image",
        ))
        if links.get("download_location"):
            result[-1]["download_location"] = links["download_location"]
    return [item for item in result if item]


def _pexels(query, api_key):
    result = []
    videos = _json_request(PEXELS_VIDEO_API, {
        "query": query, "orientation": "portrait", "per_page": 30,
    }, {"Authorization": api_key})
    for item in videos.get("videos", []):
        choices = item.get("video_files") or []
        choices = sorted(choices, key=lambda x: (int(x.get("file_size") or 10**12), abs(int(x.get("width") or 0) - 720)))
        selected = next((v for v in choices if v.get("link") and 540 <= int(v.get("width") or 0) <= 1080), None)
        user = item.get("user") or {}
        if selected:
            result.append(_candidate(
                item.get("id"), selected.get("link"), item.get("url"), "Pexels",
                item.get("url"), user.get("name"), selected.get("width"), selected.get("height"), "video",
            ))
    photos = _json_request(PEXELS_IMAGE_API, {
        "query": query, "orientation": "portrait", "per_page": 30,
    }, {"Authorization": api_key})
    for item in photos.get("photos", []):
        src = item.get("src") or {}
        result.append(_candidate(
            item.get("id"), src.get("large2x") or src.get("original"), item.get("url"),
            "Pexels", item.get("alt"), item.get("photographer"), item.get("width"),
            item.get("height"), "image",
        ))
    return [item for item in result if item]


def _openverse(query):
    payload = _json_request(OPENVERSE_API, {
        "q": query, "license_type": "commercial", "page_size": 30,
        "mature": "false",
    })
    result = []
    for item in payload.get("results", []):
        filetype = str(item.get("filetype") or "").lower().lstrip(".")
        if filetype not in {"jpg", "jpeg", "png"}:
            continue
        candidate = _candidate(
            item.get("id"), item.get("url"), item.get("foreign_landing_url"),
            "Openverse", item.get("title"), item.get("creator"), item.get("width"),
            item.get("height"), "image",
        )
        if candidate:
            candidate["license"] = item.get("license")
            candidate["license_url"] = item.get("license_url")
            candidate["license_version"] = item.get("license_version")
            result.append(candidate)
    return [item for item in result if item]


def _wikimedia(query):
    payload = _json_request(WIKIMEDIA_API, {
        "action": "query", "generator": "search", "gsrsearch": query,
        "gsrnamespace": 6, "gsrlimit": 30, "prop": "imageinfo",
        "iiprop": "url|mime|size", "iiurlwidth": 1200, "format": "json", "formatversion": 2,
    })
    pages = ((payload.get("query") or {}).get("pages") or [])
    result = []
    for item in pages:
        title = str(item.get("title") or "")
        if re.search(r"\b(map|mapa|maps)\b", title, re.IGNORECASE):
            continue
        info = next(iter(item.get("imageinfo") or []), {})
        mime = str(info.get("mime") or "").lower()
        width, height = int(info.get("width") or 0), int(info.get("height") or 0)
        if mime not in {"image/jpeg", "image/png", "video/mp4", "video/webm"}:
            continue
        if max(width, height) < 720:
            continue
        result.append(_candidate(
            item.get("pageid"), info.get("thumburl") or info.get("url"),
            "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_")),
            "Wikimedia Commons", title, "Wikimedia Commons", width, height,
            "video" if mime.startswith("video/") else "image", min_resolution=720,
        ))
    return [item for item in result if item]


def _providers():
    return (
        ("Coverr", os.environ.get("COVERR_API_KEY", "").strip(), _coverr),
        ("Pixabay", os.environ.get("PIXABAY_API_KEY", "").strip(), _pixabay),
        ("Unsplash", os.environ.get("UNSPLASH_ACCESS_KEY", "").strip(), _unsplash),
        ("Pexels", os.environ.get("PEXELS_API_KEY", "").strip(), _pexels),
        ("Openverse", "", _openverse),
        ("Wikimedia Commons", "", _wikimedia),
    )


def _dark_ppm(path, index):
    """Minimalista e nao-preto: gerado em PPM sem bibliotecas de imagem."""
    tones = ((18, 19, 23), (22, 20, 18), (17, 21, 22), (23, 21, 17))
    r, g, b = tones[index % len(tones)]
    header = f"P6\n1080 1920\n255\n".encode("ascii")
    row = bytes((r, g, b)) * 1080
    with Path(path).open("wb") as stream:
        stream.write(header)
        for _ in range(1920):
            stream.write(row)
    return str(path)


def descarregar_clipes(guiao, diretorio=None, quantidades=None):
    """Obtains unique visuals for each block through the free provider cascade."""
    if not isinstance(guiao, dict) or not isinstance(guiao.get("storyboard"), dict):
        raise ValueError("O guiao precisa de storyboard aprovado.")
    batidas = guiao["storyboard"].get("batidas")
    if not isinstance(batidas, list) or len(batidas) != 4:
        raise ValueError("O storyboard precisa de quatro blocos.")
    quantidades = list(quantidades or (2, 2, 2, 2))
    if len(quantidades) != 4 or any(not 1 <= int(q) <= 4 for q in quantidades):
        raise ValueError("Cada um dos quatro blocos precisa de 1 a 4 visuais.")
    identificador = _safe_id(guiao)
    destino_dir = Path(diretorio or VIDEO_DIR)
    destino_dir.mkdir(parents=True, exist_ok=True)
    global _USED_MEDIA
    _USED_MEDIA = set()
    # Discard only this script's dated cache so a rerun fetches fresh media.
    for old in destino_dir.glob(f"{identificador}-media-*"):
        if old.is_file():
            old.unlink()
    providers = _providers()
    visuals, credits = [], []
    real_per_block = [0, 0, 0, 0]
    errors = []
    candidate_cache = {}
    for block_index, queries in enumerate(QUERIES):
        for shot_index in range(quantidades[block_index]):
            query = queries[shot_index % len(queries)]
            chosen = None
            for name, key, search in providers:
                cache_key = (name, query)
                if cache_key not in candidate_cache:
                    try:
                        candidate_cache[cache_key] = search(query, key) if key else search(query)
                    except Exception as exc:  # provider failures are isolated and never include keys
                        errors.append(f"{name}: {type(exc).__name__}")
                        candidate_cache[cache_key] = []
                candidates = candidate_cache[cache_key]
                for candidate in candidates:
                    identity = candidate["id"]
                    if identity in _USED_MEDIA or candidate["url"] in _USED_MEDIA:
                        continue
                    path = destino_dir / f"{identificador}-media-{block_index + 1}-{shot_index + 1}"
                    try:
                        if name == "Unsplash" and candidate.get("download_location"):
                            _json_request(candidate["download_location"], {},
                                          {"Authorization": "Client-ID " + key})
                        saved, kind = _download(candidate["url"], path)
                    except Exception as exc:
                        errors.append(f"{name} media: {type(exc).__name__}")
                        continue
                    candidate.update({"path": str(saved), "kind": kind, "query": query})
                    chosen = candidate
                    _USED_MEDIA.update((identity, candidate["url"]))
                    real_per_block[block_index] += 1
                    credits.append({
                        "provider": name, "author": candidate["author"],
                        "title": candidate["title"], "url": candidate["source_url"],
                    })
                    break
                if chosen:
                    break
            if chosen is None:
                placeholder = destino_dir / f"{identificador}-media-{block_index + 1}-{shot_index + 1}.ppm"
                chosen = {"path": _dark_ppm(placeholder, block_index), "kind": "fallback_dark",
                          "provider": "local", "author": "", "url": "", "title": "fundo escuro", "query": query}
            chosen["block"] = block_index
            chosen["shot"] = shot_index
            visuals.append(chosen)
    if not any(real_per_block):
        for item in visuals:
            path = Path(item["path"])
            if path.exists() and path.parent == destino_dir:
                path.unlink()
        providers_text = ", ".join(name for name, _, _ in providers)
        raise RuntimeError(
            "Nenhuma midia real valida em qualquer bloco de fala. Fornecedores tentados: " + providers_text
        )
    return {"clipes": visuals, "visuais": visuals, "creditos": credits,
            "media_real_por_bloco": real_per_block, "erros_fornecedores": errors}


def incorporar_resultado(guiao, resultado):
    updated = dict(guiao)
    visuals = resultado.get("visuais", resultado.get("clipes", []))
    updated["visuais"] = visuals
    credits = resultado.get("creditos", [])
    updated["creditos_visuais"] = credits
    captions = str(updated.get("legenda") or "")
    captions = re.sub(r"(?im)^\s*Conteudo audiovisual fornecido por .*?(?:\n|$)", "", captions).strip()
    captions = re.sub(r"(?im)^\s*Creditos visuais:.*?(?:\n|$)", "", captions).strip()
    captions = re.sub(r"(?im)^\s*Créditos visuais:.*?(?:\n|$)", "", captions).strip()
    updated["legenda"] = captions
    return updated
