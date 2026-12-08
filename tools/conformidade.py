"""Veto determinístico de publicação, independente da decisão do modelo."""

import re


AVISO_AFILIADO = "Link de afiliado: podemos receber uma comissão, sem custo extra para ti."
AVISO_IA = "Conteúdo criado com ajuda de IA."
_PADROES_BLOQUEADOS = (
    (re.compile(r"€|\beuros?\b|\beur\b", re.IGNORECASE), "valor monetário"),
    (re.compile(r"\d+\s?%|\bpor\s+cento\b", re.IGNORECASE), "percentagem"),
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
    (
        re.compile(
            r"\b(regra|truque|método|margem)\s+(?:dos?|de)\s+\d+",
            re.IGNORECASE,
        ),
        "regra ou número sem fonte",
    ),
)
_NUMERO = re.compile(r"\b\d+(?:[.,]\d+)?\b")
_URL = re.compile(r"https?://\S+", re.IGNORECASE)


def _texto_publicavel(conteudo):
    partes = []
    for campo in ("titulo", "gancho", "linhas", "legenda", "hashtags"):
        valor = conteudo.get(campo, "")
        if isinstance(valor, (list, tuple)):
            partes.extend(str(item) for item in valor)
        elif valor:
            partes.append(str(valor))
    texto = " ".join(partes)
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
    if _NUMERO.search(texto):
        motivos.append("número sem fonte verificada")

    legenda = str(conteudo.get("legenda") or "").casefold()
    tem_afiliado = bool(conteudo.get("com_afiliado")) if afiliado is None else bool(afiliado)
    if tem_afiliado and "link de afiliado" not in legenda:
        motivos.append("falta o aviso de afiliado")
    if not ("ajuda de ia" in legenda or "criado com ia" in legenda):
        motivos.append("falta o aviso de conteúdo criado com IA")

    storyboard = conteudo.get("storyboard")
    if storyboard is not None:
        batidas = storyboard.get("batidas") if isinstance(storyboard, dict) else None
        tempos = [(0, 6), (6, 14), (14, 24), (24, 30)]
        if (
            not isinstance(storyboard, dict)
            or storyboard.get("formato") != "9:16"
            or storyboard.get("duracao_segundos") != 30
            or not isinstance(batidas, list)
            or len(batidas) != 4
        ):
            motivos.append("storyboard deve ter quatro batidas 9:16 e 30 segundos")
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
