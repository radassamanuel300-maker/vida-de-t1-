"""Humanizador: ajusta a VOZ do guiao sem mudar factos (UMA chamada). Se mexer em numeros, descarta."""
import json

from agentes.comum import motor, texto
from tools.conformidade import tem_numero_ou_medida

SISTEMA_PADRAO = "És o Humanizador do canal Vida de T1. Ajustas a voz sem mudar factos."


def humanizar(guiao, produto=None):
    try:
        voz = (texto.MEM / "voz.md").read_text(encoding="utf-8")[:2000]
    except OSError:
        voz = ""
    pedido = (
        "Humaniza o guião e a legenda em PT-PT sem alterar factos nem acrescentar afirmações. "
        "Mantém exatamente quatro blocos de fala, 110 a 165 palavras no total, para um vídeo de cerca de 50 a 55 segundos. "
        "Preserva a sequência: gancho respeitoso, valor prático, ponte para loja de essenciais em Portugal, fecho para ecrã preto. "
        "O resultado deve ter zero algarismos e zero números ou medidas por extenso. "
        "Se houver produto, conserva apenas factos sustentados pelo título do produto recebido. "
        "Responde SÓ com JSON com as chaves "
        '"linhas" (lista), "legenda" (texto) e "alteracoes" (lista de até 3 frases curtas sobre o que mudaste).\n\n'
        + json.dumps({
            "voz": voz,
            "produto_real": produto,
            "linhas": guiao["linhas"],
            "legenda": guiao["legenda"],
        }, ensure_ascii=False)
    )
    try:
        bruto, modelo = motor.executar_agente(
            "humanizador",
            [{"role": "system", "content": texto.skill("humanizador", SISTEMA_PADRAO)}, {"role": "user", "content": pedido}],
            temperatura=0.7, max_tokens=900,
        )
        d = texto.extrair_json(bruto)
        linhas_brutas = d.get("linhas")
        if not isinstance(linhas_brutas, list):
            raise ValueError("Humanizador: campo linhas deve ser uma lista com quatro blocos.")
        linhas = [str(l).strip() for l in linhas_brutas if str(l).strip()]
        legenda = str(d.get("legenda") or "").strip()
        antes = texto.numeros(" ".join(guiao["linhas"]) + " " + guiao["legenda"])
        depois = texto.numeros(" ".join(linhas) + " " + legenda)
        texto_final = " ".join([*linhas, legenda])
        palavras = texto.contar_palavras(linhas)
        if (
            len(linhas) != 4
            or not 110 <= palavras <= 165
            or antes != depois
            or tem_numero_ou_medida(texto_final)
        ):
            raise ValueError("Humanizador devolveu estrutura ou contagem de palavras invalida.")
        novo = dict(guiao, linhas=linhas[:12], legenda=legenda[:400])
        return novo, modelo, [str(a)[:120] for a in d.get("alteracoes", [])][:3]
    except RuntimeError as e:
        return guiao, "", ["humanização não feita: " + str(e)[:120]]
