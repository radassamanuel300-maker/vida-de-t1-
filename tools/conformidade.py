"""Veto determinístico de publicação, independente da decisão do modelo."""

import re
import unicodedata


AVISO_AFILIADO = "Link de afiliado: podemos receber uma comissão, sem custo extra para ti."
AVISO_IA = "Conteúdo criado com ajuda de IA."
_PADROES_BLOQUEADOS = (
    (re.compile(r"\u20ac|R\s?\$|\$|\beuros?\b|\beur\b|\breais?\b", re.IGNORECASE), "valor monetario"),
    (re.compile(r"\d+\s?%|\bpor\s+cento\b", re.IGNORECASE), "percentagem"),
    (
        re.compile(r"\b(?:pre[cç]os?|cust(?:a|am|ou|aram)|valor(?:es)?|paguei|pagaram)\s+(?:de\s+)?\d+(?:[.,]\d+)?\b", re.IGNORECASE),
        "valor monetario sem moeda explicita",
    ),
    (
        re.compile(
            r"\b(eu\s+)?(testei|comprei|experimentei|usei)\b",
            re.IGNORECASE,
        ),
        "alegação de experiência pessoal",
    ),
    (re.compile(r"\btemu\b", re.IGNORECASE), "programa de afiliados não ativo"),
    (
        re.compile(r"\b(você|vocês|ônibus|celular|geladeira|banheiro)\b", re.IGNORECASE),
        "expressão não adaptada a português de Portugal",
    ),
)
_NUMERO_EXTENSO = (
    r"(?:zero|um|uma|dois|duas|tr[eê]s|quatro|cinco|seis|sete|oito|nove|dez|"
    r"onze|doze|treze|catorze|quatorze|quinze|dezasseis|dezesseis|dezessete|"
    r"dezassete|dezoito|dezanove|dezenove|vinte|trinta|quarenta|cinquenta|"
    r"sessenta|setenta|oitenta|noventa|cem|cento|duzentos|duzentas|trezentos|"
    r"trezentas|quatrocentos|quatrocentas|quinhentos|quinhentas|seiscentos|"
    r"seiscentas|setecentos|setecentas|oitocentos|oitocentas|novecentos|"
    r"novecentas|mil)"
)
_MEDIDA_EXTENSO = re.compile(
    rf"\b{_NUMERO_EXTENSO}(?:\s+(?:e\s+)?{_NUMERO_EXTENSO}){{0,3}}\s+"
    r"(?:cent[ií]metros?|cm|metros?|m|mil[ií]metros?|mm|quil[oô]metros?|km|"
    r"polegadas?|litros?|mililitros?|ml|quilos?|quilogramas?|gramas?|graus?)\b",
    re.IGNORECASE,
)
_MEDIDA_NUMERICA = re.compile(
    r"\b\d+(?:[.,]\d+)?\s*(?:cm|mm|km|m|metros?|cent[ií]metros?|mil[ií]metros?|"
    r"quil[oô]metros?|polegadas?|litros?|ml|mililitros?|kg|quilos?|quilogramas?|"
    r"gramas?|graus?|°\s?[cf])\b",
    re.IGNORECASE,
)
_URL = re.compile(r"https?://\S+", re.IGNORECASE)


def tem_numero_ou_medida(texto):
    """Veta dinheiro, porcentagens e medidas; números editoriais simples são normais."""
    texto = str(texto)
    sem_acentos = "".join(
        caractere for caractere in unicodedata.normalize("NFKD", texto)
        if not unicodedata.combining(caractere)
    )
    return bool(
        any(padrao.search(texto) for padrao, _ in _PADROES_BLOQUEADOS[:3])
        or _MEDIDA_NUMERICA.search(texto)
        or _MEDIDA_EXTENSO.search(sem_acentos)
    )


def contar_frases(bloco):
    partes = re.split(r"(?<=[.!?])\s+", str(bloco).strip())
    return len([parte for parte in partes if parte.strip()])


def _texto_publicavel(conteudo):
    partes = []
    for campo in ("titulo", "gancho", "linhas", "legenda", "hashtags"):
        valor = conteudo.get(campo, "")
        if isinstance(valor, (list, tuple)):
            partes.extend(str(item) for item in valor)
        elif valor:
            partes.append(str(valor))
    texto = " ".join(partes)
    texto = re.sub(r"\bConteúdo audiovisual fornecido por Pexels[^\n]*", " ", texto, flags=re.IGNORECASE)
    texto = _URL.sub(" ", texto)
    texto = re.sub(r"\bT1\b|#vidadet1\b", " ", texto, flags=re.IGNORECASE)
    return texto


def validar_conteudo(conteudo, afiliado=None):
    if not isinstance(conteudo, dict):
        raise TypeError("O conteúdo tem de ser um objeto.")
    texto = _texto_publicavel(conteudo)
    motivos = [
        motivo for padrao, motivo in _PADROES_BLOQUEADOS
        if padrao.search(texto)
    ]
    if _MEDIDA_NUMERICA.search(texto):
        motivos.append("medida sem fonte verificada")
    texto_sem_acentos = "".join(
        caractere for caractere in unicodedata.normalize("NFKD", texto)
        if not unicodedata.combining(caractere)
    )
    if _MEDIDA_EXTENSO.search(texto_sem_acentos):
        motivos.append("medida por extenso sem fonte verificada")

    linhas = conteudo.get("linhas")
    if isinstance(linhas, (list, tuple)) and linhas:
        palavras = sum(len(re.findall(r"\b\w+\b", str(linha))) for linha in linhas)
        if len(linhas) != 4:
            motivos.append("guião deve ter quatro frases, uma por batida")
        if not 95 <= palavras <= 165:
            motivos.append(f"guiao com {palavras} palavras (permitido: 95 a 165)")
        for indice, bloco in enumerate(linhas, 1):
            frases = contar_frases(bloco)
            if not 2 <= frases <= 4:
                motivos.append(f"bloco {indice} tem {frases} frases (permitido: 2 a 4)")

    legenda = str(conteudo.get("legenda") or "").casefold()
    tem_afiliado = bool(conteudo.get("com_afiliado")) if afiliado is None else bool(afiliado)
    if tem_afiliado and "link de afiliado" not in legenda:
        motivos.append("falta o aviso de afiliado")
    if not ("ajuda de ia" in legenda or "criado com ia" in legenda):
        motivos.append("falta o aviso de conteúdo criado com IA")

    storyboard = conteudo.get("storyboard")
    if storyboard is not None:
        batidas = storyboard.get("batidas") if isinstance(storyboard, dict) else None
        tempos = [(0, 13), (13, 26), (26, 39), (39, 50)]
        if (
            not isinstance(storyboard, dict)
            or storyboard.get("formato") != "9:16"
            or storyboard.get("duracao_segundos") != 55
            or not isinstance(batidas, list)
            or len(batidas) != 4
        ):
            motivos.append("storyboard deve ter quatro batidas 9:16 e 55 segundos")
        else:
            for batida, (inicio, fim) in zip(batidas, tempos):
                if (
                    not isinstance(batida, dict)
                    or batida.get("inicio_segundos") != inicio
                    or batida.get("fim_segundos") != fim
                    or batida.get("personagem") != "Mikey"
                ):
                    motivos.append("tempos ou personagem do storyboard inválidos")
                    break

    return {
        "aprovado": not motivos,
        "motivos": list(dict.fromkeys(motivos)),
    }
