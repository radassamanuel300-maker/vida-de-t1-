"""Humanizador: ajusta a VOZ do guiao sem mudar factos (UMA chamada). Se mexer em numeros, descarta."""
import json

from agentes.comum import motor, texto
from tools.conformidade import contar_frases, tem_numero_ou_medida

SISTEMA_PADRAO = "Voce humaniza em portugues brasileiro natural para brasileiros que vivem em Portugal, sem alterar fatos."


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
        "Humanize o roteiro em portugues brasileiro natural para brasileiros que moram em Portugal, sem acrescentar fatos. "
        "Mantenha exatamente quatro blocos: Hook, Desenvolvimento, Ponte Comercial para a loja de essenciais em Portugal, Fecho/CTA para tela preta. "
        "Cada bloco deve ter duas a quatro frases naturais, equilibradas para dois visuais de 5 a 7 segundos; total de 95 a 165 palavras. "
        "Preserve a sequencia e os fatos. Contagens tematicas simples como 2 tipos ou dois erros podem ser mantidas. "
        "Nao generalize sobre nacionalidades ou imigracao. Nao acrescente precos, percentuais, estatisticas, metricas, medidas, resultados ou fatos de produto. "
        "Se houver produto, preserve somente fatos sustentados pelo titulo real do catalogo. Responda apenas JSON com linhas, legenda e alteracoes.\n\n"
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
