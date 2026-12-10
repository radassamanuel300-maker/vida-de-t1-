"""Humanizador: ajusta a VOZ do guiao sem mudar factos (UMA chamada). Se mexer em numeros, descarta."""
import json

from agentes.comum import motor, texto
from tools.conformidade import contar_frases, tem_numero_ou_medida

SISTEMA_PADRAO = "És o Humanizador do canal Vida de T1. Ajustas a voz sem mudar factos."


def _validar_resposta(bruto, guiao):
    d = texto.extrair_json(bruto)
    linhas_brutas = d.get("linhas")
    if not isinstance(linhas_brutas, list):
        raise ValueError("campo linhas deve ser uma lista com quatro blocos")
    linhas = [str(l).strip() for l in linhas_brutas if str(l).strip()]
    legenda = str(d.get("legenda") or "").strip()
    palavras = texto.contar_palavras(linhas)
    erros = []
    if len(linhas) != 4:
        erros.append(f"foram devolvidos {len(linhas)} blocos; sao necessarios quatro")
    if not 95 <= palavras <= 165:
        erros.append(f"foram devolvidas {palavras} palavras; permitido 95 a 165")
    for indice, linha in enumerate(linhas, 1):
        frases = contar_frases(linha)
        if not 2 <= frases <= 4:
            erros.append(f"bloco {indice} tem {frases} frases; permitido 2 a 4")
    antes = texto.numeros(" ".join(guiao["linhas"]) + " " + guiao["legenda"])
    depois = texto.numeros(" ".join(linhas) + " " + legenda)
    if antes != depois:
        erros.append("os numeros originais foram alterados")
    if tem_numero_ou_medida(" ".join([*linhas, legenda])):
        erros.append("foram introduzidos precos, metricas ou medidas sem fonte")
    if erros:
        raise ValueError("; ".join(erros))
    return d, linhas, legenda


def humanizar(guiao, produto=None):
    try:
        voz = (texto.MEM / "voz.md").read_text(encoding="utf-8")[:2000]
    except OSError:
        voz = ""
    pedido_base = (
        "Humaniza o guiao em PT-PT sem acrescentar factos. Mantem exatamente quatro blocos: Hook, "
        "Desenvolvimento, Ponte Comercial para loja de essenciais em Portugal, Fecho/CTA. Cada bloco "
        "tem 2 a 4 frases naturais e o total tem 95 a 165 palavras (42 a 58 segundos). Contagens "
        "tematicas simples como 2 tipos ou dois erros sao permitidas. Preserva a sequencia e os factos. "
        "Nao inventes precos, percentagens, estatisticas, metricas, medidas ou afirmacoes de produto. "
        "Responde apenas JSON com linhas, legenda e alteracoes.\n\n"
    )
    ultimo_erro = ""
    for ajuste in range(3):
        pedido = pedido_base + json.dumps({
            "voz": voz, "produto_real": produto, "linhas": guiao["linhas"],
            "legenda": guiao["legenda"], "erro_exato_a_corrigir": ultimo_erro,
        }, ensure_ascii=False)
        bruto, modelo = motor.executar_agente(
            "humanizador",
            [{"role": "system", "content": texto.skill("humanizador", SISTEMA_PADRAO)},
             {"role": "user", "content": pedido}],
            temperatura=0.7, max_tokens=1200,
        )
        try:
            d, linhas, legenda = _validar_resposta(bruto, guiao)
            novo = dict(guiao, linhas=linhas, legenda=legenda[:400])
            return novo, modelo, [str(a)[:120] for a in d.get("alteracoes", [])][:3]
        except ValueError as erro:
            ultimo_erro = str(erro)
            if ajuste == 2:
                raise ValueError(f"Humanizador: {ultimo_erro} (apos 2 auto-ajustes).") from erro
    raise AssertionError("ciclo interno de reparacao terminou inesperadamente")
