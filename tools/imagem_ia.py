"""Gera quatro ilustrações verticais sem texto para o vídeo Vida de T1."""

import base64
import io
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
VIDEO_DIR = RAIZ / "site" / "videos"
POLLINATIONS_URL = "https://image.pollinations.ai/prompt/"
NVIDIA_FLUX_URL = "https://ai.api.nvidia.com/v1/genai/black-forest-labs/flux.1-dev"
LARGURA = 1080
ALTURA = 1920
PALETA = {"creme": "#FFF8E8", "amarelo": "#F5C542", "preto": "#171717", "branco": "#FFFFFF"}


def _id_guiao(guiao):
    valor = str(guiao.get("id") or guiao.get("data") or "")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", valor):
        raise ValueError("O guião precisa de um id seguro para os ficheiros de cena.")
    return valor


def _prompt(batida, indice):
    visual = str(batida.get("visual") or "uma sala pequena e funcional").strip()
    variacao = (
        "enquadramento de entrada da sala",
        "vista da zona de estar",
        "pormenor de arrumação vertical",
        "vista acolhedora junto à janela",
    )[indice]
    return (
        "Ilustração vertical 9:16 para um canal português sobre viver sozinho num T1 em Portugal. "
        "Estilo consistente 2D flat com camadas de papercraft, formas limpas e sombras suaves. "
        "Paleta limitada a amarelo, creme, preto e branco. O mesmo pombo cinzento simpático chamado Mikey, "
        "com bico amarelo, aparece pequeno na cena. Apartamento T1 português, sem marcas ou logótipos. "
        f"Cena: {visual}. {variacao}. "
        "Não incluir qualquer texto, letra, número, legenda, marca de água ou tipografia na imagem."
    )


def _obter_pollinations(prompt, seed):
    parametros = urllib.parse.urlencode({
        "width": 768,
        "height": 1344,
        "model": "flux",
        "nologo": "true",
        "seed": seed,
    })
    url = POLLINATIONS_URL + urllib.parse.quote(prompt, safe="") + "?" + parametros
    pedido = urllib.request.Request(url, headers={"Accept": "image/jpeg,image/png"})
    with urllib.request.urlopen(pedido, timeout=90) as resposta:
        conteudo = resposta.read()
        if not conteudo:
            raise RuntimeError("Pollinations devolveu imagem vazia.")
        return conteudo


def _obter_nvidia(prompt, seed):
    chave = os.environ.get("NVIDIA_API_KEY", "").strip()
    if not chave:
        raise RuntimeError("NVIDIA_API_KEY não configurada.")
    pedido = urllib.request.Request(
        NVIDIA_FLUX_URL,
        data=json.dumps({
            "prompt": prompt,
            "width": 768,
            "height": 1344,
            "seed": seed,
            "steps": 30,
            "mode": "base",
        }).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {chave}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(pedido, timeout=120) as resposta:
        dados = json.loads(resposta.read().decode("utf-8"))
    artefactos = dados.get("artifacts") or []
    imagem = artefactos[0].get("base64") if artefactos and isinstance(artefactos[0], dict) else None
    if not imagem:
        raise RuntimeError("NVIDIA NIM não devolveu imagem.")
    return base64.b64decode(imagem, validate=True)


def _guardar_redimensionada(conteudo, destino):
    from PIL import Image, ImageOps

    with Image.open(io.BytesIO(conteudo)) as imagem:
        imagem = ImageOps.fit(
            imagem.convert("RGB"),
            (LARGURA, ALTURA),
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.5),
        )
        imagem.save(destino, format="JPEG", quality=92, optimize=True)


def _cena_local(indice, destino):
    """Reserva local sem texto: apartamento flat/papercraft e o mesmo Mikey."""
    from PIL import Image, ImageDraw

    imagem = Image.new("RGB", (LARGURA, ALTURA), PALETA["creme"])
    desenho = ImageDraw.Draw(imagem)
    desenho.rectangle((0, 0, LARGURA, 1160), fill="#F2E6C7")
    desenho.rectangle((0, 1160, LARGURA, ALTURA), fill="#E7D7B3")
    desenho.polygon(((0, 1180), (LARGURA, 1030), (LARGURA, ALTURA), (0, ALTURA)), fill="#D9C79D")
    # Janela e cortinas em camadas de papel.
    desenho.rounded_rectangle((600, 210, 990, 760), radius=24, fill=PALETA["branco"], outline=PALETA["preto"], width=12)
    desenho.rectangle((790, 220, 802, 750), fill=PALETA["preto"])
    desenho.rectangle((610, 475, 980, 487), fill=PALETA["preto"])
    desenho.polygon(((570, 190), (660, 190), (650, 790), (560, 790)), fill=PALETA["amarelo"])
    desenho.polygon(((945, 190), (1030, 190), (1035, 790), (955, 790)), fill=PALETA["amarelo"])

    # Mobiliário simples varia com a cena, mantendo a composição da mesma casa.
    if indice == 0:
        desenho.rectangle((120, 940, 490, 1120), fill="#C99A62", outline=PALETA["preto"], width=10)
        desenho.rectangle((155, 820, 455, 955), fill=PALETA["amarelo"], outline=PALETA["preto"], width=10)
    elif indice == 1:
        desenho.rectangle((110, 560, 510, 610), fill=PALETA["amarelo"], outline=PALETA["preto"], width=8)
        for x in (160, 280, 400):
            desenho.rectangle((x, 610, x + 24, 890), fill="#B48351", outline=PALETA["preto"], width=4)
            desenho.ellipse((x - 10, 620 + (x % 3) * 32, x + 80, 710 + (x % 3) * 32), fill="#78A47A")
        desenho.rectangle((130, 980, 500, 1060), fill="#B48351", outline=PALETA["preto"], width=8)
    elif indice == 2:
        desenho.rectangle((100, 440, 500, 495), fill=PALETA["amarelo"], outline=PALETA["preto"], width=8)
        desenho.rectangle((100, 680, 500, 735), fill=PALETA["amarelo"], outline=PALETA["preto"], width=8)
        for x, y in ((150, 500), (300, 500), (180, 745), (350, 745)):
            desenho.rounded_rectangle((x, y, x + 95, y + 145), radius=10, fill=PALETA["branco"], outline=PALETA["preto"], width=6)
    else:
        desenho.ellipse((160, 690, 500, 1030), fill=PALETA["branco"], outline=PALETA["preto"], width=12)
        desenho.ellipse((210, 735, 450, 975), fill="#D8C79B")
        desenho.rectangle((110, 1050, 520, 1130), fill="#B48351", outline=PALETA["preto"], width=8)

    # Mikey: corpo, cabeça, asa, bico e patas em formas de papel.
    cx = 805 if indice % 2 == 0 else 565
    cy = 1250
    desenho.ellipse((cx - 115, cy - 40, cx + 115, cy + 210), fill="#8A8983", outline=PALETA["preto"], width=9)
    desenho.ellipse((cx - 82, cy - 160, cx + 82, cy + 10), fill="#9D9B95", outline=PALETA["preto"], width=8)
    desenho.ellipse((cx - 45, cy + 20, cx + 62, cy + 150), fill="#6F706B", outline=PALETA["preto"], width=6)
    desenho.polygon(((cx + 72, cy - 90), (cx + 165, cy - 55), (cx + 72, cy - 20)), fill=PALETA["amarelo"], outline=PALETA["preto"])
    desenho.ellipse((cx + 28, cy - 105, cx + 45, cy - 88), fill=PALETA["preto"])
    desenho.line((cx - 40, cy + 190, cx - 65, cy + 245), fill=PALETA["preto"], width=8)
    desenho.line((cx + 45, cy + 190, cx + 70, cy + 245), fill=PALETA["preto"], width=8)
    desenho.line((cx - 88, cy + 245, cx - 20, cy + 245), fill=PALETA["amarelo"], width=14)
    desenho.line((cx + 48, cy + 245, cx + 116, cy + 245), fill=PALETA["amarelo"], width=14)
    imagem.save(destino, format="JPEG", quality=92, optimize=True)


def gerar_cenas_local(guiao, diretorio=None):
    identificador = _id_guiao(guiao)
    diretorio = Path(diretorio or VIDEO_DIR)
    diretorio.mkdir(parents=True, exist_ok=True)
    resultados = []
    for indice in range(4):
        destino = diretorio / f"{identificador}-cena-{indice + 1}.jpg"
        _cena_local(indice, destino)
        resultados.append({"caminho": str(destino), "origem": "local"})
    return {"cenas": resultados}


def gerar_cenas(guiao):
    """Guarda quatro cenas; Pollinations primeiro, NIM só com opt-in licenciado."""
    if not isinstance(guiao, dict) or not isinstance(guiao.get("storyboard"), dict):
        raise ValueError("O guião precisa de storyboard aprovado com quatro batidas.")
    batidas = guiao["storyboard"].get("batidas")
    if not isinstance(batidas, list) or len(batidas) != 4:
        raise ValueError("O storyboard precisa de quatro batidas.")
    identificador = _id_guiao(guiao)
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    resultados = []
    for indice, batida in enumerate(batidas):
        destino = VIDEO_DIR / f"{identificador}-cena-{indice + 1}.jpg"
        prompt = _prompt(batida, indice)
        seed = sum(ord(caractere) for caractere in identificador) * 10 + indice
        origem = "pollinations"
        try:
            conteudo = _obter_pollinations(prompt, seed)
            _guardar_redimensionada(conteudo, destino)
        except Exception:
            # O serviço API Trial da NVIDIA só pode ser usado para avaliação.
            # A variável de opt-in deve representar uma subscrição de produção válida.
            pode_usar_nim = os.environ.get("NVIDIA_NIM_PRODUCTION_LICENSED", "").lower() == "true"
            try:
                if not pode_usar_nim:
                    raise RuntimeError("NVIDIA NIM de produção não habilitado.")
                conteudo = _obter_nvidia(prompt, seed)
                _guardar_redimensionada(conteudo, destino)
                origem = "nvidia-nim"
            except Exception:
                _cena_local(indice, destino)
                origem = "local"
        resultados.append({"caminho": str(destino), "origem": origem})
    return {"cenas": resultados}
