"""Conformidade: regras fixas em codigo (sem modelo) + UMA revisao de factos pelo modelo.
Se as regras fixas falham, devolve logo (poupa uma chamada). Em duvida, NAO aprova."""
import json
import re

from agentes.comum import motor, texto
from tools.conformidade import contar_frases, tem_numero_ou_medida, validar_conteudo

SISTEMA_PADRAO = "Voce e Conformidade de Vida de T1. Revise fatos em portugues brasileiro natural, para brasileiros que moram em Portugal."
PROIBIDO = [
    (r"\u20ac|R\s?\$|\$|\beuros?\b|\beur\b|\breais?\b", "valor monetario"),
    (r"\d+\s?%|\bpor ?cento\b", "percentagem"),
    (r"\bdescont\w*|\bpromo\w*|\boferta\b|\bsaldos?\b", "desconto ou promoção"),
    (r"\b(eu |já )?(testei|comprei|experimentei|usei)\b", "afirma ter testado ou comprado"),
    (r"\bgaranto\w*|\bgarantid\w*|\bmilagr\w*|\bcura\w*", "promessa exagerada"),
    (r"\bganh(a|ar|e)\w* dinheiro|\brendimento\w*", "promessa de dinheiro"),
]
AVISO_AFILIADO = "Link de afiliado: podemos receber uma comissão, sem custo extra para ti."
AVISO_IA = "Conteúdo criado com ajuda de IA."


def verificar_codigo(guiao):
    if not isinstance(guiao, dict):
        return ["guião deve ser um objeto JSON"]
    linhas = guiao.get("linhas")
    if not isinstance(linhas, list) or not all(isinstance(linha, str) for linha in linhas):
        return ["campo linhas deve ser uma lista de blocos de texto"]
    legenda = guiao.get("legenda")
    titulo = guiao.get("titulo")
    if not isinstance(legenda, str) or not isinstance(titulo, str):
        return ["campos legenda e titulo devem ser texto"]
    todo = " ".join(linhas) + " " + legenda + " " + titulo
    motivos = [m for padrao, m in PROIBIDO if re.search(padrao, todo, re.IGNORECASE)]
    n = texto.contar_palavras(linhas)
    if len(linhas) != 4:
        motivos.append("guião deve ter quatro blocos de fala")
    if not 115 <= n <= 145:
        motivos.append(f"guião com {n} palavras (permitido 115 a 145, folga 95 a 165)")
    for indice, bloco in enumerate(linhas, 1):
        if not 2 <= contar_frases(bloco) <= 4:
            motivos.append(f"bloco {indice} deve ter 2 a 4 frases")
    if tem_numero_ou_medida(todo):
        motivos.append("guião contém valor monetário, percentual ou medida sem fonte")
    return motivos


def acrescentar_avisos(guiao, com_afiliado):
    legenda, adicionados = guiao["legenda"].rstrip(), []
    if com_afiliado:
        if "bio" not in legenda.lower():
            legenda += " Link na bio."
            adicionados.append("link na bio")
        if "afiliad" not in legenda.lower():
            legenda += "\n\n" + AVISO_AFILIADO
            adicionados.append("aviso de afiliado")
    if "ia" not in re.findall(r"\b\w+\b", legenda.lower()):
        legenda += ("\n\n" if "\n" not in legenda else "\n") + AVISO_IA
        adicionados.append("aviso de IA")
    return dict(guiao, legenda=legenda), adicionados


def revisar_modelo(guiao, tarefa, produto):
    pedido = (
        "Revise este roteiro em portugues brasileiro natural para brasileiros que moram em Portugal. "
        "Reprove se incluir afirmacao sobre produto que nao esteja no titulo recebido, preco, desconto, "
        "percentual, estatistica, metrica, medida inventada, alegacao de teste/compra ou promessa de resultado. "
        "Contagens tematicas simples como 2 tipos ou dois erros sao permitidas. "
        "Responda somente JSON: {\"aprovado\": true/false, \"motivos\": [frases curtas]}.\n\n"
        + json.dumps({"produto": produto, "roteiro": guiao["linhas"], "legenda": guiao["legenda"], "pilar": tarefa.get("pilar")}, ensure_ascii=False)
    )
    bruto, modelo = motor.executar_agente(
        "conformidade",
        [{"role": "system", "content": texto.skill("conformidade", SISTEMA_PADRAO)}, {"role": "user", "content": pedido}],
        temperatura=0.0, max_tokens=500,
    )
    d = texto.extrair_json(bruto)
    aprovado = d.get("aprovado") is True
    return aprovado, [str(m)[:160] for m in d.get("motivos", [])][:4], modelo


def rever(guiao, tarefa, produto):
    """Devolve (guiao_final, aprovado, motivos, modelo, avisos_adicionados)."""
    motivos = verificar_codigo(guiao)
    if motivos:
        return guiao, False, motivos, "", []
    guiao, adicionados = acrescentar_avisos(guiao, bool(tarefa.get("com_afiliado")))
    veto = validar_conteudo(guiao, bool(tarefa.get("com_afiliado")))
    if not veto["aprovado"]:
        return guiao, False, veto["motivos"], "", adicionados
    try:
        aprovado, motivos, modelo = revisar_modelo(guiao, tarefa, produto)
    except (RuntimeError, ValueError, KeyError, TypeError) as e:  # em duvida, nao aprova
        return guiao, False, ["revisão de factos indisponível: " + str(e)[:120]], "", adicionados
    if not aprovado and not motivos:
        motivos = ["reprovado sem motivo indicado"]
    return guiao, aprovado, motivos, modelo, adicionados
