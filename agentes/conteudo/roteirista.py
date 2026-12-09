"""Roteirista: escreve o guiao do dia a partir da decisao do CEO (UMA chamada ao modelo)."""
import json

from agentes.comum import motor, texto

SISTEMA_PADRAO = "És o Roteirista do canal Vida de T1 (animação 2D, PT-PT). Escreves guiões curtos sem inventar factos."


def gerar(tarefa, produto, feedback=None):
    contexto = {
        "decisao_do_ceo": {k: tarefa.get(k) for k in ("pilar", "formato", "ideia", "com_afiliado", "nota")},
        "produto": produto,  # unico sitio de onde podem vir factos sobre o produto
        "corrigir_estes_problemas": feedback or [],
    }
    pedido = (
        "Escreve o guião do vídeo de hoje (50 a 68 palavras no total, faladas em até 28 segundos). "
        "Responde SÓ com um objeto JSON com as chaves: "
        '"titulo" (curto), "gancho" (a primeira frase, que prende), '
        '"linhas" (lista de 6 a 9 frases curtas, a primeira é o gancho), '
        '"legenda" (1 a 2 frases + convite a seguir), "hashtags" (3 a 5, cada uma a começar por #). '
        "Se houver produto, os únicos factos permitidos sobre ele são os do título em 'produto'. "
        "Não uses preços, percentagens, descontos, nem 'eu testei/comprei'. Não inventes números nem estatísticas.\n\n"
        + json.dumps(contexto, ensure_ascii=False)
    )
    bruto, modelo = motor.executar_agente(
        "roteirista",
        [{"role": "system", "content": texto.skill("roteirista", SISTEMA_PADRAO)}, {"role": "user", "content": pedido}],
        temperatura=0.8, max_tokens=900,
    )
    d = texto.extrair_json(bruto)
    linhas = [str(l).strip() for l in d.get("linhas", []) if str(l).strip()][:12]
    if len(linhas) < 4:
        raise ValueError("guião com poucas linhas")
    tags = [("#" + str(t).strip().lstrip("#")) for t in d.get("hashtags", []) if str(t).strip()][:5]
    if "#vidadet1" not in [t.lower() for t in tags]:
        tags.append("#vidadet1")
    return {
        "titulo": str(d.get("titulo") or "")[:120],
        "gancho": str(d.get("gancho") or linhas[0])[:200],
        "linhas": linhas,
        "legenda": str(d.get("legenda") or "")[:400],
        "hashtags": tags,
    }, modelo
