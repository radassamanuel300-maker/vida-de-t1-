"""Roteirista: escreve o guiao do dia a partir da decisao do CEO (UMA chamada ao modelo)."""
import json

from agentes.comum import motor, texto
from tools.conformidade import tem_numero_ou_medida

SISTEMA_PADRAO = "És o Roteirista do canal Vida de T1 (vídeo vertical, PT-PT). Escreves guiões úteis sem inventar factos."


def gerar(tarefa, produto, feedback=None):
    contexto = {
        "decisao_do_ceo": {k: tarefa.get(k) for k in ("pilar", "formato", "ideia", "com_afiliado", "nota")},
        "produto": produto,  # unico sitio de onde podem vir factos sobre o produto
        "corrigir_estes_problemas": feedback or [],
    }
    pedido = (
        "Escreve um guião de 110 a 165 palavras, para cerca de 50 a 55 segundos de vídeo. "
        "Usa exatamente quatro blocos em 'linhas': gancho comparativo respeitoso (Portugal/Brasil ou experiência de imigração), "
        "valor prático para viver num T1, ponte natural para a loja de essenciais em Portugal, e fecho que prepara um ecrã preto final. "
        "Cada linha é um bloco de fala e pode conter várias frases. Não generalizes sobre nacionalidades ou imigrantes. "
        "Não uses algarismos nem números ou medidas por extenso. "
        "Responde SÓ com um objeto JSON com as chaves: "
        '"titulo" (curto), "gancho" (a primeira frase, que prende), '
        '"linhas" (lista de exatamente quatro frases curtas, a primeira é o gancho), '
        '"legenda" (1 a 2 frases + convite a seguir), "hashtags" (3 a 5, cada uma a começar por #). '
        "Se houver produto, os únicos factos permitidos sobre ele são os do título em 'produto'. "
        "Se houver produto, usa apenas o produto real recebido do catálogo site/produtos.json e só factos do título. "
        "Não uses preços, percentagens, descontos, números, medidas, nem 'eu testei/comprei'.\n\n"
        + json.dumps(contexto, ensure_ascii=False)
    )
    bruto, modelo = motor.executar_agente(
        "roteirista",
        [{"role": "system", "content": texto.skill("roteirista", SISTEMA_PADRAO)}, {"role": "user", "content": pedido}],
        temperatura=0.8, max_tokens=900,
    )
    d = texto.extrair_json(bruto)
    linhas_brutas = d.get("linhas")
    if not isinstance(linhas_brutas, list):
        raise ValueError("Campo linhas do Roteirista tem de ser uma lista com quatro blocos.")
    linhas = [str(l).strip() for l in linhas_brutas if str(l).strip()]
    if len(linhas) != 4:
        raise ValueError("O guião deve ter exatamente quatro blocos de fala.")
    palavras = texto.contar_palavras(linhas)
    verificacao = " ".join([str(d.get("titulo") or ""), str(d.get("gancho") or ""), *linhas, str(d.get("legenda") or "")])
    if not 110 <= palavras <= 165:
        raise ValueError(f"O guiao deve ter 110 a 165 palavras; recebeu {palavras}.")
    if tem_numero_ou_medida(verificacao):
        raise ValueError("O guião não pode conter números ou medidas por extenso.")
    hashtags = d.get("hashtags", [])
    if not isinstance(hashtags, list):
        hashtags = []
    tags = [("#" + str(t).strip().lstrip("#")) for t in hashtags if str(t).strip()][:5]
    if "#vidadet1" not in [t.lower() for t in tags]:
        tags.append("#vidadet1")
    return {
        "titulo": str(d.get("titulo") or "")[:120],
        "gancho": str(d.get("gancho") or linhas[0])[:200],
        "linhas": linhas,
        "legenda": str(d.get("legenda") or "")[:400],
        "hashtags": tags,
    }, modelo
