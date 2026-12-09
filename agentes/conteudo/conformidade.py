"""Conformidade: regras fixas em codigo (sem modelo) + UMA revisao de factos pelo modelo.
Se as regras fixas falham, devolve logo (poupa uma chamada). Em duvida, NAO aprova."""
import json
import re
import unicodedata

from agentes.comum import motor, texto
from tools.conformidade import validar_conteudo

SISTEMA_PADRAO = "És o agente de Conformidade do canal Vida de T1. Reprovas qualquer afirmação não sustentada."
_MEDIDAS_EXTENSO = re.compile(
    r"\b(?:zero|um|uma|dois|duas|tres|quatro|cinco|seis|sete|oito|nove|dez|onze|"
    r"doze|treze|catorze|quatorze|quinze|dezasseis|dezessete|dezoito|dezanove|"
    r"dezenove|vinte|trinta|quarenta|cinquenta|sessenta|setenta|oitenta|noventa|"
    r"cem|cento|mil)(?:\s+(?:e\s+)?(?:zero|um|uma|dois|duas|tres|quatro|cinco|"
    r"seis|sete|oito|nove|dez|onze|doze|treze|catorze|quatorze|quinze|dezasseis|"
    r"dezessete|dezoito|dezanove|dezenove|vinte|trinta|quarenta|cinquenta|sessenta|"
    r"setenta|oitenta|noventa|cem|cento|mil)){0,3}\s+(?:centimetros?|cm|metros?|m|"
    r"milimetros?|mm|quilometros?|km|polegadas?|litros?|mililitros?|ml|quilos?|"
    r"quilogramas?|gramas?|graus?)\b",
    re.IGNORECASE,
)
PROIBIDO = [
    (r"€|\beuros?\b|\beur\b", "valor em euros"),
    (r"\d+\s?%|\bpor ?cento\b", "percentagem"),
    (r"\bdescont\w*|\bpromo\w*|\boferta\b|\bsaldos?\b", "desconto ou promoção"),
    (r"\b(eu |já )?(testei|comprei|experimentei|usei)\b", "afirma ter testado ou comprado"),
    (r"\bgaranto\w*|\bgarantid\w*|\bmilagr\w*|\bcura\w*", "promessa exagerada"),
    (r"\bganh(a|ar|e)\w* dinheiro|\brendimento\w*", "promessa de dinheiro"),
]
AVISO_AFILIADO = "Link de afiliado: podemos receber uma comissão, sem custo extra para ti."
AVISO_IA = "Conteúdo criado com ajuda de IA."


def verificar_codigo(guiao):
    todo = " ".join(guiao["linhas"]) + " " + guiao["legenda"] + " " + guiao["titulo"]
    motivos = [m for padrao, m in PROIBIDO if re.search(padrao, todo, re.IGNORECASE)]
    n = texto.contar_palavras(guiao["linhas"])
    if not 50 <= n <= 68:
        motivos.append(f"guião com {n} palavras (permitido 50 a 68)")
    todo_sem_acentos = "".join(c for c in unicodedata.normalize("NFKD", todo) if not unicodedata.combining(c))
    if _MEDIDAS_EXTENSO.search(todo_sem_acentos):
        motivos.append("medida por extenso sem fonte")
    if n / 2.5 > 28:
        motivos.append("script may exceed 28 seconds of speech")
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
        "Revê este guião. Reprova se disser algo sobre o produto que não esteja no título do produto, "
        "se contiver preço, desconto, estatística ou número inventado, se afirmar que alguém testou ou comprou, "
        "ou se prometer resultados (saúde, dinheiro, garantias). Responde SÓ com JSON: "
        '{"aprovado": true/false, "motivos": [frases curtas]}.\n\n'
        + json.dumps({"produto": produto, "guiao": guiao["linhas"], "legenda": guiao["legenda"], "pilar": tarefa.get("pilar")}, ensure_ascii=False)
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
