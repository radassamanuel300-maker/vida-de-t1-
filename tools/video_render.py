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


async def _guardar_audio(texto, caminho):
    try:
        import edge_tts
    except ImportError as exc:
        raise RuntimeError("Dependência edge-tts em falta; instala requirements.txt.") from exc
    await edge_tts.Communicate(texto, VOZ).save(str(caminho))


def _gerar_audio(texto, caminho):
    try:
        asyncio.run(_guardar_audio(texto, caminho))
    except RuntimeError as exc:
        if "asyncio.run()" in str(exc):
            raise RuntimeError("O renderizador tem de ser executado fora de um event loop.") from exc
        raise
    except Exception as exc:
        raise RuntimeError(f"Edge TTS não conseguiu gerar a voz: {type(exc).__name__}: {exc}") from exc
    if not caminho.is_file() or caminho.stat().st_size == 0:
        raise RuntimeError("Edge TTS terminou sem criar o ficheiro de áudio.")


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


def _executar_ffmpeg(frames, audio, video, temporario, duracoes=None):
    executavel = shutil.which("ffmpeg")
    if not executavel:
        raise RuntimeError("ffmpeg do sistema não foi encontrado no PATH.")
    lista = temporario / "cenas.txt"
    linhas = []
    duracoes = list(duracoes or (fim - inicio for inicio, fim in INTERVALOS))
    if len(duracoes) != len(frames) or any(duracao <= 0 for duracao in duracoes):
        raise ValueError("Cada frame precisa de uma duração positiva no vídeo.")
    if abs(sum(duracoes) - DURACAO) > 0.01:
        raise ValueError("As durações dos frames têm de somar 30 segundos.")
    for frame, duracao in zip(frames, duracoes):
        linhas.append(f"file '{_citar_concat(frame)}'")
        linhas.append(f"duration {duracao:.3f}")
    linhas.append(f"file '{_citar_concat(frames[-1])}'")
    lista.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    comando = [
        executavel, "-y", "-f", "concat", "-safe", "0", "-i", str(lista),
        "-i", str(audio),
        "-filter_complex", "[1:a]apad=pad_dur=30,atrim=0:30[aout]",
        "-map", "0:v:0", "-map", "[aout]",
        "-vf",
        "fps=30,scale=1080:1920,zoompan=z='1+0.00004*on':"
        "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:"
        "s=1080x1920:fps=30,format=yuv420p",
        "-t", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(video),
    ]
    try:
        subprocess.run(
            comando,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
    except subprocess.CalledProcessError as exc:
        if video.exists():
            video.unlink()
        detalhe = (exc.stderr or str(exc))[-1200:]
        raise RuntimeError(f"ffmpeg falhou com código {exc.returncode}: {detalhe}") from exc
    if not video.is_file() or video.stat().st_size == 0:
        raise RuntimeError("ffmpeg terminou sem criar o vídeo MP4.")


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


def renderizar_video(ficheiro):
    """Gera áudio, legendas e MP4 para um guião aprovado sem alterar o texto."""
    caminho_relativo, caminho_guiao = _normalizar_caminho_guiao(ficheiro)
    dados = json.loads(caminho_guiao.read_text(encoding="utf-8"))
    batidas = _validar_guiao(dados)
    removidos = _remover_mp4_antigos()
    identificador = _id_video(dados, caminho_relativo)
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    video = VIDEO_DIR / f"{identificador}.mp4"
    legenda = VIDEO_DIR / f"{identificador}.srt"
    url_video = url_video_para_guiao(dados, caminho_relativo)
    texto = " ".join(linha.strip() for linha in dados["linhas"])

    with tempfile.TemporaryDirectory(prefix="vida-t1-video-") as nome_temporario:
        temporario = Path(nome_temporario)
        try:
            from PIL import Image, ImageDraw
        except ImportError as exc:
            raise RuntimeError("Dependência Pillow em falta; instala requirements.txt.") from exc
        audio = temporario / "voz.mp3"
        srt_temporario = temporario / f"{identificador}.srt"
        _gerar_audio(texto, audio)
        _escrever_srt(batidas, srt_temporario)
        frames, duracoes = [], []
        medidor = ImageDraw.Draw(Image.new("RGB", (1, 1)))
        for indice, (batida, (inicio, fim)) in enumerate(zip(batidas, INTERVALOS)):
            texto_fala = " ".join(item.strip() for item in batida["fala"] if item.strip())
            cartao_falas = (120, 1305, 960, 1475)
            blocos = _dividir_texto_em_blocos(
                medidor,
                texto_fala,
                cartao_falas,
            )
            duracao_bloco = (fim - inicio) / len(blocos)
            for bloco_indice, bloco in enumerate(blocos):
                frame = temporario / f"cena-{indice + 1}-{bloco_indice + 1}.png"
                _desenhar_cena(dados, batida, indice, frame, texto_fala=bloco)
                frames.append(frame)
                duracoes.append(duracao_bloco)
        _executar_ffmpeg(frames, audio, video, temporario, duracoes)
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
