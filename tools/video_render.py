"""Renderizador local 9:16 de guiões aprovados, usando Edge TTS, Pillow e ffmpeg."""

import asyncio
import copy
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlparse

from tools.conformidade import validar_conteudo
from tools.memoria import MEMORIA


RAIZ = Path(__file__).resolve().parents[1]
SITE = RAIZ / "site"
VIDEO_DIR = SITE / "videos"
LARGURA = 1080
ALTURA = 1920
DURACAO = 55
TEMPOS_BATIDAS = ((0, 13), (13, 26), (26, 39), (39, 50))
TEMPO_CARTAO_FINAL = 2.5
ALVO_FALA_SEGUNDOS = 47.0
RATE_VOZ = "+6%"
VOZ = "pt-BR-FranciscaNeural"

# Legendas: 3-5 palavras curtas por bloco, sincronizadas via WordBoundary
FONTE_LEGENDA = "Arial"
TAMANHO_LEGENDA = 22
COR_TEXTO = "#FFFFFF"
COR_BORDA = "#000000"
GROSSURA_BORDA = 3
COR_SOMBRA = "#000000"
DESPLACAMENTO_SOMBRA = 2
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


def _gerar_subtitulo_ass(batidas, palavras_por_bloco=3):
    """Gera um bloco .ass com 3-5 palavras curtas por subtítulo, sincronizado.
    Formato: Dialogue:0,MM:ss:mm,mmm,mmm, Default,,0000,0000,0000
    Cores: fundo branco, borda preta grossa, sombra."""
    LINHAS = []
    for batida in batidas:
        fala = batida.get("fala", [])
        # Quebrar em grupos de 3-5 palavras
        todas_palavras = []
        for frase in fala:
            todas_palavras.extend(frase.split())
        # Agrupar em chunks de 3-5 palavras (step 4 → chunks de 3 a 5)
        chunks = []
        for i in range(0, len(todas_palavras), 4):
            chunk = todas_palavras[i:i+5]
            if chunk:
                chunks.append(" ".join(chunk))
        if not chunks and todas_palavras:
            chunks = [" ".join(todas_palavras[:5])]
        if not chunks:
            chunks = [""]
        inicio = batida.get("inicio_segundos", 0)
        fim = batida.get("fim_segundos", 55)
        duracao = max(fim - inicio, 1)
        for idx, texto_chunk in enumerate(chunks[:4]):
            # Distribuir temporalmente; último subtítulo termina no fim da batida
            if len(chunks) == 1:
                t_inicio = inicio
                t_fim = fim
            else:
                passo = duracao / max(len(chunks) - 1, 1)
                t_inicio = inicio + int(idx * passo)
                t_fim = min(t_inicio + int(passo), fim)
            # Montar linha .ass com concatenacao para evitar backslash em f-string
            linha = (
                f"Dialogue: 0,{t_inicio:d}:{t_fim:d}:00,000,000,000,"
                f"Default,,0,0,0,0,0,0 "
            )
            overrides = (
                f"\\b1\\bord{GROSSURA_BORDA}\\blur1\\shad1"
                f"\\fad({int(t_inicio*100):d},{int(t_fim*100):d)}"
                f"\\c&H{COR_TEXTO[1:7]}&\\3c&H{COR_BORDA[1:7]}&\\fn{FONTE_LEGENDA}\\fs{TAMANHO_LEGENDA}"
                f"\\blur1\\shad1\\pos(160,{ALTURA - 50})"
            )
            linha += overrides + " " + texto_chunk
            LINHAS.append(linha)
    return "\n".join(LINHAS) if LINHAS else ""


def _validar_guiao(dados):
    if not isinstance(dados, dict) or dados.get("estado") != "aprovado":
        raise PermissionError("O renderizador só aceita guiões aprovados pela Conformidade.")
    if dados.get("idioma") != "pt-BR":
        raise ValueError("O guiao precisa ser identificado como pt-BR; regenere-o pelo ciclo de conteudo.")
    storyboard = dados.get("storyboard")
    batidas = storyboard.get("batidas") if isinstance(storyboard, dict) else None
    if (
        not isinstance(storyboard, dict)
        or storyboard.get("formato") != "9:16"
        or storyboard.get("duracao_segundos") != DURACAO
        or not isinstance(batidas, list)
        or len(batidas) != len(TEMPOS_BATIDAS)
    ):
        raise ValueError("O storyboard tem de ter quatro batidas 9:16 de cerca de 55 segundos.")
    for batida, (inicio, fim) in zip(batidas, TEMPOS_BATIDAS):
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
            raise ValueError("As quatro batidas têm de cobrir o guião de 50 segundos.")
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


def _remover_mp4_antigos(identificador_atual=None):
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    removidos = []
    preservar = {
        f"{identificador_atual}.mp4",
        f"{identificador_atual}.srt",
    } if identificador_atual else set()
    for ficheiro in VIDEO_DIR.iterdir():
        if not ficheiro.is_file():
            continue
        nome = ficheiro.name.casefold()
        artefacto_video = ficheiro.suffix.casefold() in {".mp4", ".srt"}
        cena_antiga = re.search(r"-(?:cena|scene)-\d+\.(?:jpg|jpeg|png)$", nome)
        if (artefacto_video and ficheiro.name not in preservar) or cena_antiga:
            ficheiro.unlink()
            removidos.append(ficheiro.name)
    return removidos


def _srt_tempo(segundos):
    milissegundos = round(segundos * 1000)
    horas, resto = divmod(milissegundos, 3_600_000)
    minutos, resto = divmod(resto, 60_000)
    segundos, milissegundos = divmod(resto, 1000)
    return f"{horas:02}:{minutos:02}:{segundos:02},{milissegundos:03}"


def _agrupar_word_boundary(limites, max_palavras=4):
    grupos = []
    inicio = 0
    while inicio < len(limites):
        restantes = len(limites) - inicio
        tamanho = min(5, restantes)
        if restantes - tamanho in (1, 2):
            tamanho = 3
        fim = inicio + tamanho
        grupo = limites[inicio:fim]
        texto = " ".join(str(item.get("text") or "").strip() for item in grupo).strip()
        if texto:
            start = max(0.0, float(grupo[0]["offset"]))
            end = max(start + 0.08, float(grupo[-1]["offset"]) + float(grupo[-1]["duration"]))
            grupos.append((start, end, texto))
        inicio = fim
    return grupos


def _escrever_srt_sincronizado(limites, caminho, produto=None):
    cues = _agrupar_word_boundary(limites, 4)
    saida = [f"{n}\n{_srt_tempo(ini)} --> {_srt_tempo(fim)}\n{texto}\n"
             for n, (ini, fim, texto) in enumerate(cues, 1)]
    caminho.write_text("\n".join(saida), encoding="utf-8")


def _ass_tempo(segundos):
    total = max(0.0, float(segundos))
    horas = int(total // 3600)
    resto = total - horas * 3600
    minutos = int(resto // 60)
    resto -= minutos * 60
    secs = int(resto)
    cent = int(round((resto - secs) * 100))
    if cent == 100:
        cent, secs = 0, secs + 1
    return f"{horas}:{minutos:02}:{secs:02}.{cent:02}"


# Branco, borda preta grossa, sombra, parte inferior (Alignment=2) sem tapar o rosto.
ESTILO_LEGENDA_ASS = (
    "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
    "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
    "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
    "Alignment, MarginL, MarginR, MarginV, Encoding\n"
    "Style: Padrao,Arial,54,&H00FFFFFF,&H000000FF,&H00000000,&HC0000000,"
    "-1,0,0,0,100,100,0,0,1,4,2,2,40,40,320,1"
)


def _associar_legenda_ass(limites, caminho):
    cues = _agrupar_word_boundary(limites, 4)
    cabeca = (
        "[Script Info]\nTitle: Vida de T1\nScriptType: v4.00+\n"
        "PlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\n"
        + ESTILO_LEGENDA_ASS + "\n\n[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, "
        "MarginV, Effect, Text\n"
    )
    linhas = []
    for ini, fim, texto in cues:
        limpo = texto.replace("{", "(").replace("}", ")").replace("\n", " ")
        linhas.append(
            f"Dialogue: 0,{_ass_tempo(ini)},{_ass_tempo(fim)},Padrao,,0,0,0,,{limpo}"
        )
    caminho.write_text(cabeca + "\n".join(linhas) + "\n", encoding="utf-8")


def _escrever_ass_sincronizado(limites, caminho, produto=None):
    _associar_legenda_ass(limites, caminho)

async def _guardar_audio(texto, caminho, rate=RATE_VOZ):
    try:
        import edge_tts
    except ImportError as exc:
        raise RuntimeError("Dependência edge-tts em falta; instala requirements.txt.") from exc
    comunicacao = edge_tts.Communicate(
        texto, VOZ, rate=rate, boundary="WordBoundary"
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


def _gerar_audio(texto, caminho, rate=RATE_VOZ):
    try:
        limites = asyncio.run(_guardar_audio(texto, caminho, rate))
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


def _criar_ecra_final(caminho, produto, creditos=None):
    from PIL import Image, ImageDraw

    imagem = Image.new("RGB", (LARGURA, ALTURA), (0, 0, 0))
    draw = ImageDraw.Draw(imagem)
    secoes = [
        ("Veja o link na bio", 64),
        ("Se não estiver na bio deste perfil, está no Instagram @vidadet1", 43),
    ]
    if produto:
        secoes.append(("Link de afiliado: podemos receber comissão, sem custo extra.", 38))
    nomes = list(dict.fromkeys(
        str(item.get("provider") or "Media") +
        (" / " + str(item.get("author")) if item.get("author") else "")
        for item in (creditos or [])
        if str(item.get("provider") or "") != "local"
    ))
    secoes.append(("Créditos visuais: " + (", ".join(nomes[:8]) if nomes else "acervos gratuitos"), 28))
    secoes.append(("Conteúdo criado com ajuda de IA.", 32))
    topo = 240
    posicoes = []
    for _, tamanho in secoes:
        altura = _fonte(tamanho, True).getbbox("?gj")[3] + 14
        posicoes.append((topo, topo + 220))
        topo += 270
    for (texto, tamanho), (y1, y2) in zip(secoes, posicoes):
        fonte = _fonte(tamanho, True)
        linhas = _quebrar_linhas(draw, texto, fonte, 900)
        altura = draw.textbbox((0, 0), "\u00c1gj", font=fonte)[3] + 12
        total = len(linhas) * altura
        y = y1 + max(0, (y2 - y1 - total) // 2)
        for linha in linhas:
            largura = draw.textlength(linha, font=fonte)
            draw.text(((LARGURA - largura) / 2, y), linha, font=fonte, fill="#FFF8E8")
            y += altura
    imagem.save(caminho, format="JPEG", quality=92)


def _duracao_ffprobe(caminho):
    executavel = shutil.which("ffprobe")
    if not executavel:
        raise RuntimeError("ffprobe nao encontrado no PATH; e necessario para fixar a duracao ao audio.")
    resultado = subprocess.run(
        [executavel, "-v", "error", "-show_entries", "format=duration", "-of",
         "default=noprint_wrappers=1:nokey=1", str(caminho)],
        check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=30,
    )
    try:
        duracao = float((resultado.stdout or "").strip())
    except ValueError as exc:
        raise RuntimeError("ffprobe nao devolveu a duracao do audio.") from exc
    if not 1 <= duracao <= 120:
        raise RuntimeError(f"Duracao de audio fora do limite: {duracao:.2f}s.")
    return duracao


def _executar_ffmpeg(frames, audio, video, temporario, duracoes=None, legenda=None, ecra_final=None):
    executavel = shutil.which("ffmpeg")
    if not executavel:
        raise RuntimeError("ffmpeg executable was not found on PATH.")
    duracoes = [float(x) for x in (duracoes or ())]
    if not 4 <= len(frames) <= 16 or len(duracoes) != len(frames) or any(d <= 0 for d in duracoes):
        raise ValueError("O render exige de 1 a 4 visuais unicos por bloco e duracoes sincronizadas ao audio.")
    card_path = Path(ecra_final or (Path(temporario) / "ecra-preto-final.jpg"))
    if not card_path.exists():
        _criar_ecra_final(card_path, False)
    audio_duration = _duracao_ffprobe(audio)
    total = audio_duration + TEMPO_CARTAO_FINAL
    comando = [executavel, "-y"]
    extensoes_imagem = {".jpg", ".jpeg", ".png", ".ppm"}
    for frame, duracao in zip(frames, duracoes):
        if Path(frame).suffix.lower() in extensoes_imagem:
            comando += ["-loop", "1", "-framerate", "24", "-t", f"{duracao + 0.1:.4f}", "-i", str(frame)]
        else:
            comando += ["-stream_loop", "-1", "-i", str(frame)]
    comando += ["-loop", "1", "-framerate", "24", "-t", f"{TEMPO_CARTAO_FINAL:.3f}", "-i", str(card_path), "-i", str(audio)]
    filtros = []
    for indice, (frame, duracao) in enumerate(zip(frames, duracoes)):
        base = f"[{indice}:v]scale=1080:1920:force_original_aspect_ratio=increase:flags=fast_bilinear,crop=1080:1920,"
        if Path(frame).suffix.lower() in extensoes_imagem:
            base += "zoompan=z='min(1+on*0.00035,1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=24,"
        else:
            base += "fps=24,"
        filtros.append(base + f"trim=duration={duracao:.4f},setpts=PTS-STARTPTS,setsar=1,format=yuv420p[v{indice}]")
    card_index = len(frames)
    audio_index = card_index + 1
    filtros.append(f"[{card_index}:v]scale=1080:1920:flags=fast_bilinear,fps=24,trim=duration={TEMPO_CARTAO_FINAL},setpts=PTS-STARTPTS,setsar=1,format=yuv420p[v{card_index}]")
    entradas = "".join(f"[v{i}]" for i in range(len(frames) + 1))
    filtros.append(f"{entradas}concat=n={len(frames) + 1}:v=1:a=0[vbase]")
    anterior = "vbase"
    if legenda is None:
        raise ValueError("O render exige ficheiro .ass de legendas para queimar no MP4.")
    legenda_path = Path(legenda)
    if legenda_path.suffix.lower() != ".ass" or not legenda_path.is_file():
        raise ValueError("O ficheiro de legendas tem de ser .ass existente para queimar no MP4.")
    ass = str(legenda_path.resolve()).replace("\\", "/").replace(":", r"\:").replace("'", r"\'")
    filtros.append(f"[{anterior}]ass='{ass}'[vout]")
    anterior = "vout"
    filtros.append(f"[{audio_index}:a]apad=pad_dur={TEMPO_CARTAO_FINAL},atrim=0:{total:.6f}[aout]")
    comando += ["-filter_complex_threads", "2", "-filter_complex", ";".join(filtros), "-map", f"[{anterior}]", "-map", "[aout]",
                "-t", f"{total:.4f}", "-r", "24", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-threads", "2",
                "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(video)]
    try:
        subprocess.run(comando, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=300)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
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


def _duracoes_batidas(limites, linhas):
    duracoes = []
    cursor, inicio = 0, 0.0
    for linha in linhas:
        cursor = min(len(limites), cursor + len(str(linha).split()))
        if cursor <= 0:
            raise ValueError("Não foi possível alinhar o bloco do guião à voz.")
        evento = limites[cursor - 1]
        fim = float(evento["offset"]) + float(evento["duration"])
        if fim <= inicio:
            raise ValueError("Os WordBoundary do guião não estão em ordem temporal.")
        duracoes.append(fim - inicio)
        inicio = fim
    if cursor != len(limites):
        duracoes[-1] += float(limites[-1]["offset"]) + float(limites[-1]["duration"]) - inicio
    return duracoes



def _quantidade_cortes(duracao_bloco):
    import math

    if duracao_bloco <= 7.5:
        return 1
    return min(4, max(1, math.ceil(duracao_bloco / 7.0)))


def _planejar_visuais(limites, linhas, duracao_audio):
    blocos = _duracoes_batidas(limites, linhas)
    blocos[-1] += float(duracao_audio) - sum(blocos)
    if any(d <= 0 for d in blocos):
        raise ValueError("Duracao de bloco de fala invalida; nao e possivel sincronizar visuais.")
    quantidades = [_quantidade_cortes(d) for d in blocos]
    duracoes = [d / quantidade for d, quantidade in zip(blocos, quantidades) for _ in range(quantidade)]
    if any(d <= 0 for d in duracoes):
        raise ValueError("Nao foi possivel dividir o audio em cortes positivos.")
    # Absorb floating point rounding in the final shot; this must not reject a valid voice.
    duracoes[-1] += float(duracao_audio) - sum(duracoes)
    return duracoes, quantidades


def _duracoes_visuais(limites, linhas, duracao_audio):
    return _planejar_visuais(limites, linhas, duracao_audio)[0]

def _guardar_assets_no_guiao(caminho, guiao, resultado):
    from tools.pexels import incorporar_resultado

    atualizado = incorporar_resultado(guiao, resultado)
    atualizado.pop("clipes_pexels", None)
    atualizado.pop("visuais", None)
    caminho.write_text(json.dumps(atualizado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return atualizado


def renderizar_video(ficheiro, clipes=None):
    """Gera voz pt-BR, visuais de duracao dinamica, legendas e cartao final."""
    caminho_relativo, caminho_guiao = _normalizar_caminho_guiao(ficheiro)
    dados = json.loads(caminho_guiao.read_text(encoding="utf-8"))
    _validar_guiao(dados)
    identificador = _id_video(dados, caminho_relativo)
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    video, legenda = VIDEO_DIR / f"{identificador}.mp4", VIDEO_DIR / f"{identificador}.srt"
    url_video = url_video_para_guiao(dados, caminho_relativo)
    texto = " ".join(linha.strip() for linha in dados["linhas"])
    with tempfile.TemporaryDirectory(prefix="vida-t1-video-") as nome_temporario:
        temporario = Path(nome_temporario)
        audio = temporario / "voz.mp3"
        srt_temporario = temporario / f"{identificador}.srt"
        ass_temporario = temporario / f"{identificador}.ass"
        limites = _gerar_audio(texto, audio, RATE_VOZ)
        if len(limites) < 95:
            raise RuntimeError("A voz nao contem WordBoundary suficientes para o roteiro de 95-165 palavras.")
        duracao_audio = _duracao_ffprobe(audio)
        produto = _produto_afiliado(dados)
        _escrever_srt_sincronizado(limites, srt_temporario, produto)
        _escrever_ass_sincronizado(limites, ass_temporario, produto)
        duracoes, quantidades = _planejar_visuais(limites, dados["linhas"], duracao_audio)
        assets = clipes
        esperado = sum(quantidades)
        if not isinstance(assets, list) or len(assets) < esperado or any(
            not isinstance(item, dict) or not Path(str(item.get("path") or "")).is_file()
            for item in assets[:esperado]
        ):
            from tools.pexels import descarregar_clipes
            resultado_media = descarregar_clipes(dados, quantidades=quantidades)
            assets = resultado_media.get("visuais", [])
            if len(assets) != esperado:
                raise RuntimeError("A cascata de media nao devolveu o numero de visuais calculado para a fala.")
            dados = _guardar_assets_no_guiao(caminho_guiao, dados, resultado_media)
        assets = assets[:esperado]
        cenas = [Path(item["path"]) for item in assets]
        cartao = temporario / "ecra-preto-final.jpg"
        _criar_ecra_final(cartao, bool(produto), dados.get("creditos_visuais", []))
        _executar_ffmpeg(cenas, audio, video, temporario, duracoes, ass_temporario, cartao)
        shutil.copy2(srt_temporario, legenda)
    _associar_url(caminho_guiao, dados, url_video)
    removidos = _remover_mp4_antigos(identificador)
    return {
        "video": str(video), "url_video": url_video, "legendas": str(legenda),
        "voz": VOZ, "segundos": round(duracao_audio + TEMPO_CARTAO_FINAL, 2),
        "removidos": removidos,
    }
