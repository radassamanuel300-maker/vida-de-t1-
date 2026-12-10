"""Roteirista: escreve o guiao do dia a partir da decisao do CEO (UMA chamada ao modelo)."""
import json

from agentes.comum import motor, texto
from tools.conformidade import contar_frases, tem_numero_ou_medida

SISTEMA_PADRAO = "Voc\u00ea escreve roteiros em portugu\u00eas brasileiro natural para brasileiros que moram em Portugal, sem inventar fatos."


def _validar_resposta(bruto):
    dados = texto.extrair_json(bruto)
    linhas_brutas = dados.get("linhas")
    erros = []
    if not isinstance(linhas_brutas, list):
        raise ValueError("Campo linhas tem de ser uma lista com quatro blocos.")
    linhas = [str(linha).strip() for linha in linhas_brutas if str(linha).strip()]
    if len(linhas) != 4:
        erros.append(f"foram devolvidos {len(linhas)} blocos; sao necessarios quatro")
    palavras = texto.contar_palavras(linhas)
    if not 95 <= palavras <= 165:
        erros.append(f"foram devolvidas {palavras} palavras; permitido 95 a 165")
    for indice, linha in enumerate(linhas, 1):
        frases = contar_frases(linha)
        if not 2 <= frases <= 4:
            erros.append(f"bloco {indice} tem {frases} frases; permitido 2 a 4")
    verificacao = " ".join([
        str(dados.get("titulo") or ""),
        str(dados.get("gancho") or ""),
        *linhas,
        str(dados.get("legenda") or ""),
    ])
    if tem_numero_ou_medida(verificacao):
        erros.append("ha numeros, precos, metricas ou medidas sem fonte")
    if erros:
        raise ValueError("; ".join(erros))
    hashtags = dados.get("hashtags", [])
    if not isinstance(hashtags, list):
        hashtags = []
    tags = ["#" + str(tag).strip().lstrip("#") for tag in hashtags if str(tag).strip()][:5]
    if "#vidadet1" not in [tag.lower() for tag in tags]:
        tags.append("#vidadet1")
    return {
        "titulo": str(dados.get("titulo") or "")[:120],
        "gancho": str(dados.get("gancho") or linhas[0])[:200],
        "linhas": linhas,
        "legenda": str(dados.get("legenda") or "")[:400],
        "hashtags": tags,
    }


def gerar(tarefa, produto, feedback=None):
    contexto = {
        "decisao_do_ceo": {k: tarefa.get(k) for k in ("pilar", "formato", "ideia", "com_afiliado", "nota")},
        "produto": produto,
        "corrigir_estes_problemas": feedback or [],
    }
    pedido_base = (
        "Escreva um roteiro em portugues brasileiro natural para brasileiros que moram em Portugal, com 95 a 165 palavras. "
        "Use exatamente quatro blocos: Hook, Desenvolvimento, Ponte Comercial para a loja de essenciais em Portugal, Fecho/CTA para a tela preta. "
        "Cada bloco deve ter duas a quatro frases naturais, equilibradas para dois visuais de 5 a 7 segundos. "
        "O Hook pode falar de Portugal vs Brasil ou imigracao com respeito, sem generalizacoes. O Desenvolvimento traz valor pratico verificavel; "
        "a Ponte Comercial e natural, transparente e sem pressao; o Fecho prepara o cartao final. "
        "Contagens simples ligadas ao tema sao permitidas, por exemplo 2 tipos de imigrantes ou dois erros. "
        "Nao invente precos, percentuais, estatisticas, metricas, medidas, descontos, resultados ou fatos de produto. "
        "Responda apenas JSON com titulo, gancho, linhas (quatro blocos), legenda e hashtags. "
        "Se houver produto, use somente o titulo real recebido do catalogo. Nao diga que alguem testou ou comprou.\n\n"
    )
    ultimo_erro = ""
    for ajuste in range(3):
        contexto["erro_exato_a_corrigir"] = ultimo_erro
        pedido = pedido_base + json.dumps(contexto, ensure_ascii=False)
        bruto, modelo = motor.executar_agente(
            "roteirista",
            [
                {"role": "system", "content": texto.skill("roteirista", SISTEMA_PADRAO)},
                {"role": "user", "content": pedido},
            ],
            temperatura=0.8,
            max_tokens=900,
        )
        try:
            return _validar_resposta(bruto), modelo
        except ValueError as erro:
            ultimo_erro = str(erro)
            if ajuste == 2:
                raise ValueError(f"Roteirista: {ultimo_erro} (apos 2 auto-ajustes).") from erro
    raise AssertionError("ciclo interno de reparacao terminou inesperadamente")
