"""Renderizador local 9:16 de guiões aprovados, usando Edge TTS, Pillow e ffmpeg."""

import asyncio
import copy
import json
import os
import re
import shutil
import subprocess
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

from tools.conformidade import validar_conteudo
from tools.memoria import MEMORIA


RAIZ = Path(__file__).resolve().parents[1]
SITE = RAIZ / "site"
VIDEO_DIR = SITE / "videos"
LARGURA = 1080
ALTURA = 1920
DURACAO = 30
VOZ = "pt-PT-DuarteNeural"
INTERVALOS = ((0, 6), (6, 14), (14, 24), (24, 30))
CREME = "#FFF8E8"
AMARELO = "#F5C542"
PRETO = "#171717"
CINZENTO = "#77746C"


def _normalizar_caminho_guiao(caminho):
    if not isinstance(caminho, str):
        raise TypeError("O caminho do guião tem de ser texto.")
    relativo = caminho.strip().replace("\\", "/")
    if relativo.startswith("memoria/"):
        relativo = relativo[len("memoria/"):]
    partes = relativo.split("/")
    if (
        not relativo.startswith("guioes/")
        or any(parte in ("", ".", "..") or ":" in parte for parte in partes)
        or not relativo.lower().endswith(".json")
    ):
        raise ValueError("Indica um guião JSON dentro de memoria/guioes/.")
    destino = (MEMORIA / Path(*partes)).resolve()
    try:
        destino.relative_to(MEMORIA)
    except ValueError as exc:
        raise ValueError("O guião tem de permanecer dentro de memoria/guioes/.") from exc
    return relativo, destino


def _validar_guiao(dados):
    if not isinstance(dados, dict) or dados.get("estado") != "aprovado":
        raise PermissionError("O renderizador só aceita guiões aprovados pela Conformidade.")
    storyboard = dados.get("storyboard")
    batidas = storyboard.get("batidas") if isinstance(storyboard, dict) else None
    if (
        not isinstance(storyboard, dict)
        or storyboard.get("formato") != "9:16"
        or storyboard.get("duracao_segundos") != DURACAO
        or not isinstance(batidas, list)
        or len(batidas) != len(INTERVALOS)
    ):
        raise ValueError("O storyboard tem de ter quatro batidas 9:16 de 30 segundos.")
    for batida, (inicio, fim) in zip(batidas, INTERVALOS):
        if (
            not isinstance(batida, dict)
            or batida.get("inicio_segundos") != inicio
            or batida.get("fim_segundos") != fim
            or not isinstance(batida.get("fala"), list)
            or not all(
                isinstance(fala, str) and fala.strip()
                for fala in batida["fala"]
            )
        ):
            raise ValueError("As batidas têm de cobrir 0-6, 6-14, 14-24 e 24-30 segundos.")
    validacao = validar_conteudo(dados, dados.get("com_afiliado"))
    if not validacao["aprovado"]:
        raise PermissionError("Veto da Conformidade: " + "; ".join(validacao["motivos"]))
    linhas = dados.get("linhas")
    if not isinstance(linhas, list) or not linhas or not all(
        isinstance(linha, str) and linha.strip() for linha in linhas
    ):
        raise ValueError("O guião precisa de linhas de voz não vazias.")
    falas = [
        fala.strip()
        for batida in batidas
        for fala in batida["fala"]
        if isinstance(fala, str) and fala.strip()
    ]
    if falas != [linha.strip() for linha in linhas]:
        raise ValueError("As falas do storyboard têm de preservar todas as linhas aprovadas.")
    return batidas


def _id_video(dados, caminho_guiao):
    identificador = str(
        dados.get("id") or dados.get("data") or Path(caminho_guiao).stem
    ).strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", identificador):
        raise ValueError("O identificador do vídeo só pode conter letras, números, _ e -.")
    return identificador


def url_video_para_guiao(dados, caminho_guiao):
    identificador = _id_video(dados, caminho_guiao)
    base = os.environ.get("SITE_BASE_URL", "").strip()
    if not base:
        base = "https://radassamanuel300-maker.github.io/vida-de-t1-"
    parsed = urlparse(base)
    if (
        parsed.scheme.lower() != "https"
        or not parsed.netloc
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("SITE_BASE_URL tem de ser um URL HTTPS sem query nem fragmento.")
    return f"{base.rstrip('/')}/videos/{identificador}.mp4"


def _remover_mp4_antigos(agora=None):
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    limite = (agora or datetime.now(timezone.utc)) - timedelta(days=3)
    removidos = []
    for ficheiro in VIDEO_DIR.glob("*.mp4"):
        modificado = datetime.fromtimestamp(ficheiro.stat().st_mtime, timezone.utc)
        if modificado < limite:
            ficheiro.unlink()
            removidos.append(ficheiro.name)
    return removidos


def _srt_tempo(segundos):
    milissegundos = round(segundos * 1000)
    horas, resto = divmod(milissegundos, 3_600_000)
    minutos, resto = divmod(resto, 60_000)
    segundos, milissegundos = divmod(resto, 1000)
    return f"{horas:02}:{minutos:02}:{segundos:02},{milissegundos:03}"


def _escrever_srt(batidas, caminho):
    blocos = []
    for numero, (batida, (inicio, fim)) in enumerate(zip(batidas, INTERVALOS), 1):
        texto = " ".join(item.strip() for item in batida["fala"] if item.strip())
        blocos.append(
            f"{numero}\n{_srt_tempo(inicio)} --> {_srt_tempo(fim)}\n{texto}\n"
        )
    caminho.write_text("\n".join(blocos), encoding="utf-8")


def _agrupar_word_boundary(limites, max_palavras=5):
    grupos = []
    for inicio in range(0, len(limites), max_palavras):
        grupo = limites[inicio:inicio + max_palavras]
        texto = " ".join(str(item.get("text") or "").strip() for item in grupo).strip()
        if not texto:
            continue
        start = max(0.0, float(grupo[0]["offset"]))
        end = max(start + 0.08, float(grupo[-1]["offset"]) + float(grupo[-1]["duration"]))
        grupos.append((start, end, texto))
    return grupos


def _escrever_srt_sincronizado(limites, caminho, produto=None):
    cues = _agrupar_word_boundary(limites, 5)
    fecho = float(limites[-1]["offset"]) + float(limites[-1]["duration"])
    extras = [("Conteúdo criado",), ("com ajuda de IA.",)]
    if produto:
        extras.extend((("Link na bio.",), ("Link de afiliado.",),
                       ("Podemos receber comissão.",), ("Sem custo extra para ti.",)))
    passo = min(0.45, max(0.30, (DURACAO - fecho) / max(1, len(extras))))
    cursor = max(fecho, DURACAO - passo * len(extras))
    cues.extend((cursor + i * passo, cursor + (i + 1) * passo, texto[0])
                for i, texto in enumerate(extras))
    saida = [f"{n}\n{_srt_tempo(ini)} --> {_srt_tempo(fim)}\n{texto}\n"
             for n, (ini, fim, texto) in enumerate(cues, 1)]
    caminho.write_text("\n".join(saida), encoding="utf-8")

async def _guardar_audio(texto, caminho):
    try:
        import edge_tts
    except ImportError as exc:
        raise RuntimeError("Dependência edge-tts em falta; instala requirements.txt.") from exc
    comunicacao = edge_tts.Communicate(
        texto, VOZ, rate="+15%", boundary="WordBoundary"
    )
    limites = []
    with caminho.open("wb") as audio:
        async for chunk in comunicacao.stream():
            if chunk.get("type") == "audio":
                audio.write(chunk.get("data", b""))
            elif chunk.get("type") == "WordBoundary":
                limites.append({
                    "offset": float(chunk["offset"]) / 10_000_000,
                    "duration": float(chunk["duration"]) / 10_000_000,
                    "text": str(chunk.get("text") or ""),
                })
    if not limites:
        raise RuntimeError("Edge TTS não devolveu eventos WordBoundary.")
    return limites


def _gerar_audio(texto, caminho):
    try:
        limites = asyncio.run(_guardar_audio(texto, caminho))
    except RuntimeError as exc:
        if "asyncio.run()" in str(exc):
            raise RuntimeError("O renderizador tem de ser executado fora de um event loop.") from exc
        raise
    except Exception as exc:
        raise RuntimeError(f"Edge TTS não conseguiu gerar a voz: {type(exc).__name__}: {exc}") from exc
    if not caminho.is_file() or caminho.stat().st_size == 0:
        raise RuntimeError("Edge TTS terminou sem criar o ficheiro de áudio.")
    return limites


def _fonte(tamanho, negrito=False):
    try:
        from PIL import ImageFont
    except ImportError as exc:
        raise RuntimeError("Dependência Pillow em falta; instala requirements.txt.") from exc

    candidatos = []
    if os.name == "nt":
        candidatos.append(Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / (
            "arialbd.ttf" if negrito else "arial.ttf"
        ))
    candidatos.extend((
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if negrito else
             "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if negrito else
             "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"),
    ))
    for candidato in candidatos:
        if candidato.is_file():
            return ImageFont.truetype(str(candidato), tamanho)
    return ImageFont.load_default(size=tamanho)


def _quebrar_linhas(draw, texto, fonte, largura):
    resultado = []
    linha = ""
    for palavra in texto.split():
        if draw.textlength(palavra, font=fonte) > largura:
            if linha:
                resultado.append(linha)
                linha = ""
            parte = ""
            for caractere in palavra:
                tentativa = parte + caractere
                if parte and draw.textlength(tentativa, font=fonte) > largura:
                    resultado.append(parte)
                    parte = caractere
                else:
                    parte = tentativa
            linha = parte
            continue
        tentativa = f"{linha} {palavra}".strip()
        if linha and draw.textlength(tentativa, font=fonte) > largura:
            resultado.append(linha)
            linha = palavra
        else:
            linha = tentativa
    if linha:
        resultado.append(linha)
    return resultado


def _medir_linhas(draw, linhas, fonte, espaco):
    caixa = draw.textbbox((0, 0), "Ágj", font=fonte)
    altura_linha = caixa[3] - caixa[1] + espaco
    return max(0, altura_linha * len(linhas) - espaco), altura_linha


def _ajustar_texto(draw, texto, caixa, maximo, minimo, negrito, espaco):
    x1, y1, x2, y2 = caixa
    tamanhos = list(range(maximo, minimo - 1, -4))
    if tamanhos[-1] != minimo:
        tamanhos.append(minimo)
    for tamanho in tamanhos:
        fonte = _fonte(tamanho, negrito)
        linhas = _quebrar_linhas(draw, texto, fonte, x2 - x1)
        altura_total, altura_linha = _medir_linhas(draw, linhas, fonte, espaco)
        if altura_total <= y2 - y1:
            return fonte, linhas, altura_linha, True
    fonte = _fonte(minimo, negrito)
    linhas = _quebrar_linhas(draw, texto, fonte, x2 - x1)
    _, altura_linha = _medir_linhas(draw, linhas, fonte, espaco)
    return fonte, linhas, altura_linha, False


def _dividir_texto_em_blocos(draw, texto, caixa, maximo=52, minimo=28, negrito=True, espaco=10):
    x1, y1, x2, y2 = caixa
    fonte, linhas, altura_linha, cabe = _ajustar_texto(
        draw, texto, caixa, maximo, minimo, negrito, espaco
    )
    if cabe:
        return [" ".join(linhas)]
    max_linhas = max(1, (y2 - y1 + espaco) // altura_linha)
    return [
        " ".join(linhas[inicio:inicio + max_linhas])
        for inicio in range(0, len(linhas), max_linhas)
    ]


def _texto_em_bloco(draw, texto, caixa, fonte, cor=PRETO, espaco=12, tamanho_minimo=8):
    x1, y1, x2, y2 = caixa
    tamanho_inicial = int(getattr(fonte, "size", 28))
    negrito = tamanho_inicial in (34, 55, 42, 39, 27, 24) or tamanho_inicial >= 39
    fonte, linhas, altura_linha, cabe = _ajustar_texto(
        draw,
        texto,
        caixa,
        tamanho_inicial,
        min(tamanho_minimo, tamanho_inicial),
        negrito,
        espaco,
    )
    if not cabe:
        # Os campos estáticos (título e aviso) também encolhem até caber.
        fonte, linhas, altura_linha, _ = _ajustar_texto(
            draw, texto, caixa, tamanho_inicial, 5, negrito, espaco
        )
    altura_total, _ = _medir_linhas(draw, linhas, fonte, espaco)
    y = y1 + max(0, (y2 - y1 - altura_total) // 2)
    for linha in linhas:
        draw.text((x1, y), linha, font=fonte, fill=cor)
        y += altura_linha


def _desenhar_mikey(draw, indice):
    deslocamento = (-35, 20, 45, 0)[indice]
    cx = 540 + deslocamento
    draw.ellipse((cx - 245, 465, cx + 245, 1115), fill="#E9DDAF")
    # Camadas simples de papel: corpo, asa, cabeça e bico.
    draw.ellipse((cx - 180, 680, cx + 180, 1080), fill=CREME, outline=PRETO, width=12)
    draw.ellipse((cx - 145, 785, cx + 100, 1010), fill=AMARELO, outline=PRETO, width=9)
    draw.ellipse((cx - 125, 510, cx + 125, 765), fill=CREME, outline=PRETO, width=12)
    draw.polygon(
        ((cx + 115, 620), (cx + 240, 675), (cx + 115, 720)),
        fill=AMARELO,
        outline=PRETO,
    )
    draw.ellipse((cx + 55, 575, cx + 86, 606), fill=PRETO)
    draw.line((cx - 70, 1075, cx - 95, 1140), fill=PRETO, width=12)
    draw.line((cx + 65, 1075, cx + 90, 1140), fill=PRETO, width=12)
    draw.line((cx - 125, 1140, cx - 45, 1140), fill=AMARELO, width=17)
    draw.line((cx + 60, 1140, cx + 140, 1140), fill=AMARELO, width=17)


def _desenhar_cena(dados, batida, indice, destino, texto_fala=None):
    try:
        from PIL import Image, ImageDraw
    except ImportError as exc:
        raise RuntimeError("Dependência Pillow em falta; instala requirements.txt.") from exc

    imagem = Image.new("RGB", (LARGURA, ALTURA), CREME)
    draw = ImageDraw.Draw(imagem)
    draw.rectangle((0, 0, LARGURA, 30), fill=AMARELO)
    draw.text((70, 72), "VIDA DE T1", font=_fonte(34, True), fill=PRETO)
    draw.text((930, 78), f"{indice + 1:02}/04", font=_fonte(27, True), fill=CINZENTO)
    draw.rounded_rectangle((70, 150, 1010, 1240), radius=42, fill=AMARELO)
    _desenhar_mikey(draw, indice)

    if indice == 2:
        titulo = str(dados.get("titulo") or "Vida de T1")
        _texto_em_bloco(
            draw, titulo, (115, 245, 965, 410), _fonte(52, True), espaco=8
        )

    falas = texto_fala or " ".join(item.strip() for item in batida["fala"] if item.strip())
    draw.rounded_rectangle((70, 1260, 1010, 1515), radius=34, fill="#FFFFFF")
    _texto_em_bloco(
        draw,
        falas,
        (120, 1305, 960, 1475),
        _fonte(52, True),
        espaco=10,
        tamanho_minimo=28,
    )

    if indice == 3:
        draw.rounded_rectangle((165, 1545, 915, 1645), radius=28, fill=AMARELO)
        _texto_em_bloco(
            draw, "Link na bio", (195, 1560, 885, 1630), _fonte(42, True)
        )
        avisos = (
            "Alguns links são de afiliado; podemos receber uma comissão, "
            "sem custo extra para ti. Conteúdo criado com ajuda de IA."
        )
        _texto_em_bloco(
            draw, avisos, (95, 1680, 985, 1855), _fonte(27), espaco=8
        )
    else:
        draw.text(
            (70, 1790),
            "Conteúdo criado com ajuda de IA.",
            font=_fonte(24),
            fill=CINZENTO,
        )

    imagem.save(destino, format="PNG")


def _citar_concat(caminho):
    return caminho.as_posix().replace("'", "'\\''")


def _executar_ffmpeg(frames, audio, video, temporario, duracoes=None, legenda=None):
    executavel = shutil.which("ffmpeg")
    if not executavel:
        raise RuntimeError("ffmpeg executable was not found on PATH.")
    transicao = 0.45
    duracoes = list(duracoes or (6, 8, 10, 7.35))
    if len(frames) != 4 or len(duracoes) != 4 or any(d <= transicao for d in duracoes):
        raise ValueError("Video needs four images and positive durations.")
    if abs(sum(duracoes) - (DURACAO + 3 * transicao)) > 0.02:
        raise ValueError("Scene durations and transitions must produce 30 seconds.")
    comando = [executavel, "-y"]
    for frame, duracao in zip(frames, duracoes):
        comando += ["-loop", "1", "-framerate", "24", "-t", f"{duracao:.3f}", "-i", str(frame)]
    comando += ["-i", str(audio)]
    filtros = []
    for indice, duracao in enumerate(duracoes):
        filtros.append(
            f"[{indice}:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
            f"zoompan=z='min(zoom+0.0005,1.08)':x='iw/2-(iw/zoom/2)':"
            f"y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=24,setsar=1,format=yuv420p[v{indice}]"
        )
    acumulado, anterior = duracoes[0], "v0"
    for indice in range(1, 4):
        saida = f"vx{indice}"
        offset = acumulado - transicao * indice
        filtros.append(f"[{anterior}][v{indice}]xfade=transition=fade:duration={transicao}:offset={offset:.3f}[{saida}]")
        anterior = saida
        acumulado += duracoes[indice]
    if legenda is not None:
        srt = str(Path(legenda).resolve()).replace("\\", "/").replace(":", r"\:").replace("'", r"\'")
        filtros.append(f"[{anterior}]subtitles='{srt}':force_style='FontName=Arial,FontSize=22,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=3,Outline=2,Alignment=2,MarginV=210'[vout]")
        anterior = "vout"
    filtros.append("[4:a]apad=pad_dur=30,atrim=0:30[aout]")
    comando += ["-filter_complex", ";".join(filtros), "-map", f"[{anterior}]", "-map", "[aout]",
                "-t", "30", "-r", "24", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(video)]
    try:
        subprocess.run(comando, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    except subprocess.CalledProcessError as exc:
        if video.exists():
            video.unlink()
        detalhe = (exc.stderr or str(exc))[-1200:]
        raise RuntimeError(f"ffmpeg failed with exit code {exc.returncode}: {detalhe}") from exc
    if not video.is_file() or video.stat().st_size == 0:
        raise RuntimeError("ffmpeg terminou sem criar o MP4 video.")

def _associar_url(caminho_guiao, dados_originais, url_video):
    dados_atuais = json.loads(caminho_guiao.read_text(encoding="utf-8"))
    original_sem_url = copy.deepcopy(dados_originais)
    atual_sem_url = copy.deepcopy(dados_atuais)
    original_sem_url.pop("url_video", None)
    atual_sem_url.pop("url_video", None)
    if atual_sem_url != original_sem_url:
        raise RuntimeError("O guião mudou durante a renderização; a URL não foi associada.")
    dados_atuais["url_video"] = url_video
    temporario = caminho_guiao.with_suffix(caminho_guiao.suffix + ".tmp")
    try:
        temporario.write_text(
            json.dumps(dados_atuais, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        os.replace(temporario, caminho_guiao)
    finally:
        if temporario.exists():
            temporario.unlink()


def _produto_afiliado(dados):
    if not dados.get("com_afiliado") or not dados.get("produto_id"):
        return None
    try:
        produtos = json.loads((SITE / "produtos.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    for produto in produtos if isinstance(produtos, list) else []:
        if not isinstance(produto, dict) or str(produto.get("id")) != str(dados["produto_id"]):
            continue
        parsed = urlparse(str(produto.get("link_afiliado") or ""))
        if parsed.scheme == "https" and parsed.netloc and not parsed.username and not parsed.password:
            return produto
    return None


def _cartao_final(caminho, produto):
    from PIL import Image, ImageDraw
    with Image.open(caminho) as entrada:
        imagem = entrada.convert("RGB")
    if not produto:
        return
    draw = ImageDraw.Draw(imagem)
    draw.rounded_rectangle((55, 1530, 1025, 1870), radius=36, fill="#171717")
    textos = [str(produto.get("titulo") or "Produto confirmado")[:100],
              "Link na bio - link de afiliado", "Podemos receber comissao, sem custo extra para ti."]
    fonte = _fonte(32, True)
    linhas = [linha for texto in textos for linha in _quebrar_linhas(draw, texto, fonte, 850)]
    while len(linhas) * 46 > 300 and getattr(fonte, "size", 32) > 24:
        fonte = _fonte(fonte.size - 2, True)
        linhas = [linha for texto in textos for linha in _quebrar_linhas(draw, texto, fonte, 850)]
    y = 1555
    for linha in linhas:
        draw.text((95, y), linha, font=fonte, fill="#FFF8E8")
        y += 46
    imagem.save(caminho, format="JPEG", quality=92)


def renderizar_video(ficheiro):
    """Gera voz, legendas temporizadas e quatro cenas animadas a 24 fps."""
    caminho_relativo, caminho_guiao = _normalizar_caminho_guiao(ficheiro)
    dados = json.loads(caminho_guiao.read_text(encoding="utf-8"))
    batidas = _validar_guiao(dados)
    removidos = _remover_mp4_antigos()
    identificador = _id_video(dados, caminho_relativo)
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    video, legenda = VIDEO_DIR / f"{identificador}.mp4", VIDEO_DIR / f"{identificador}.srt"
    url_video = url_video_para_guiao(dados, caminho_relativo)
    texto = " ".join(linha.strip() for linha in dados["linhas"])
    with tempfile.TemporaryDirectory(prefix="vida-t1-video-") as nome_temporario:
        temporario = Path(nome_temporario)
        audio, srt_temporario = temporario / "voz.mp3", temporario / f"{identificador}.srt"
        limites = _gerar_audio(texto, audio)
        fim_fala = max(float(item["offset"]) + float(item["duration"]) for item in limites)
        if fim_fala > 28:
            raise RuntimeError("Voiceover exceeds 28 seconds; shorten the script before rendering.")
        produto = _produto_afiliado(dados)
        _escrever_srt_sincronizado(limites, srt_temporario, produto)
        cenas = [VIDEO_DIR / f"{identificador}-cena-{indice}.jpg" for indice in range(1, 5)]
        if not all(cena.is_file() for cena in cenas):
            from tools.imagem_ia import gerar_cenas_local
            gerar_cenas_local(dados, VIDEO_DIR)
        ultima_cena = temporario / "cena-final.jpg"
        shutil.copy2(cenas[-1], ultima_cena)
        cenas[-1] = ultima_cena
        _cartao_final(cenas[-1], produto)
        cursor, limites_cenas = 0, [0.0]
        for batida in batidas:
            palavras = sum(len(re.findall(r"\b\w+\b", fala)) for fala in batida["fala"])
            cursor = min(len(limites), cursor + palavras)
            evento = limites[max(0, cursor - 1)]
            fim = float(evento["offset"]) + float(evento["duration"])
            limites_cenas.append(max(limites_cenas[-1] + 0.3, min(29.0, fim)))
        limites_cenas[-1] = DURACAO
        duracoes = [limites_cenas[i + 1] - limites_cenas[i] for i in range(4)]
        duracoes[-1] += 3 * 0.45
        _executar_ffmpeg(cenas, audio, video, temporario, duracoes, srt_temporario)
        shutil.copy2(srt_temporario, legenda)



    _associar_url(caminho_guiao, dados, url_video)
    removidos.extend(_remover_mp4_antigos())
    return {
        "video": str(video),
        "url_video": url_video,
        "legendas": str(legenda),
        "voz": VOZ,
        "segundos": DURACAO,
        "removidos": removidos,
    }
