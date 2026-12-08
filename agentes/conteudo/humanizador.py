"""Humanizador: ajusta a VOZ do guiao sem mudar factos (UMA chamada). Se mexer em numeros, descarta."""
import json

from agentes.comum import motor, texto

SISTEMA_PADRAO = "És o Humanizador do canal Vida de T1. Ajustas a voz sem mudar factos."


def humanizar(guiao):
    try:
        voz = (texto.MEM / "voz.md").read_text(encoding="utf-8")[:2000]
    except OSError:
        voz = ""
    pedido = (
        "Reescreve o guião e a legenda para soarem naturais e com a voz do canal (ver 'voz'), em PT-PT. "
        "NÃO mudes factos, NÃO acrescentes nem retires números, NÃO acrescentes afirmações novas. "
        "Mantém o mesmo número de linhas (±1). Responde SÓ com JSON com as chaves "
        '"linhas" (lista), "legenda" (texto) e "alteracoes" (lista de até 3 frases curtas sobre o que mudaste).\n\n'
        + json.dumps({"voz": voz, "linhas": guiao["linhas"], "legenda": guiao["legenda"]}, ensure_ascii=False)
    )
    try:
        bruto, modelo = motor.executar_agente(
            "humanizador",
            [{"role": "system", "content": texto.skill("humanizador", SISTEMA_PADRAO)}, {"role": "user", "content": pedido}],
            temperatura=0.7, max_tokens=900,
        )
        d = texto.extrair_json(bruto)
        linhas = [str(l).strip() for l in d.get("linhas", []) if str(l).strip()]
        legenda = str(d.get("legenda") or "").strip()
        antes = texto.numeros(" ".join(guiao["linhas"]) + " " + guiao["legenda"])
        depois = texto.numeros(" ".join(linhas) + " " + legenda)
        if not linhas or abs(len(linhas) - len(guiao["linhas"])) > 1 or antes != depois:
            return guiao, "", ["humanização descartada: mexeu em factos ou na estrutura"]
        novo = dict(guiao, linhas=linhas[:12], legenda=legenda[:400])
        return novo, modelo, [str(a)[:120] for a in d.get("alteracoes", [])][:3]
    except (RuntimeError, ValueError, KeyError, TypeError) as e:
        return guiao, "", ["humanização não feita: " + str(e)[:120]]
