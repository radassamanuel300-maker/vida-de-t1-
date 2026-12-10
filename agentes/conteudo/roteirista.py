"""Roteirista: escreve o guiao do dia a partir da decisao do CEO (UMA chamada ao modelo)."""
import json

from agentes.comum import motor, texto
from tools.conformidade import contar_frases, tem_numero_ou_medida

SISTEMA_PADRAO = "Voc\u00ea escreve roteiros em portugu\u00eas brasileiro natural para brasileiros que moram em Portugal, sem inventar fatos."

# Tom robotico de blog: falado no Reels, nao lido de um artigo.
TOM_BLOG = (
    "primeiro erro comum", "segundo erro comum", "erro comum mais",
    "investir em textos", "investir em texto", "nesse artigo", "neste artigo",
    "neste post", "nesse texto", "vale ressaltar", "ressaltando que",
    "em conclusao", "em conclusão", "diante disso", "outrossim",
    "primeiramente", "em primeiro lugar,", "no mundo atual",
)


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
    if not 115 <= palavras <= 145:
        erros.append(f"foram devolvidas {palavras} palavras; permitido 115 a 145 (folga para 95 a 165)")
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
        erros.append("ha precos, moedas, percentagens ou medidas fisicas sem fonte")
    texto_baixo = verificacao.casefold()
    if any(frase in texto_baixo for frase in TOM_BLOG):
        erros.append(
            "tom robotico de blog (ex.: 'primeiro erro comum', 'investir em textos'); "
            "escreva como brasileiro conversando no Reels, gancho direto e frases curtas"
        )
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
    decisao_tematica = " ".join(str(tarefa.get(chave) or "") for chave in ("pilar", "formato", "ideia", "nota")).casefold()
    tema_custos = any(chave in decisao_tematica for chave in ("custo", "comparacao", "comparação", "despesa"))
    pedido_base = (
        "Escreva um roteiro em portugues brasileiro natural para brasileiros que moram em Portugal. Mire 115 a 145 palavras; o limite valido absoluto e 95 a 165 palavras. "
        "Use exatamente quatro blocos: Hook, Desenvolvimento, Ponte Comercial para a loja de essenciais em Portugal, Fecho/CTA para a tela preta. "
        "Cada bloco deve ter duas ou tres frases curtas e naturais, como brasileiro conversando no Reels: gancho direto na primeira frase. "
        "Proibido tom robotico de blog: nada de 'primeiro erro comum', 'investir em textos', 'neste artigo', 'vale ressaltar' ou listas de artigo. "
        "O Hook pode falar de Portugal vs Brasil ou imigracao com respeito, sem generalizacoes. O Desenvolvimento traz valor pratico verificavel; "
        "a Ponte Comercial e natural, transparente e sem pressao; o Fecho prepara o cartao final. "
        "Nunca escreva euros, reais, valores monetarios, porcentagens ou medidas, mesmo como exemplo. Contagens editoriais simples como T1, 2 tipos, 3 passos e minutos sao permitidas. "
        "Responda apenas JSON com titulo, gancho, linhas (quatro blocos), legenda e hashtags. "
        "Se houver produto, use somente o titulo real recebido do catalogo. Nao diga que alguem testou ou comprou.\n\n"
    )
    if tema_custos:
        pedido_base += "Como o pilar e custos/comparacao, compare somente habitos e categorias de despesas, sem qualquer cifra, moeda, porcentagem ou medida; mantenha o alvo de 115 a 145 palavras.\n\n"
    ultimo_erro = ""
    for ajuste in range(3):
        contexto["erro_exato_a_corrigir"] = ultimo_erro
        ajuste_explicito = (
            "AUTO-AJUSTE: corrija o erro exato acima. Se excedeu 165 palavras ou incluiu numero proibido, "
            "enxugue cada bloco para 2-3 frases curtas e remova todo preco, valor monetario, porcentagem e medida. "
            "Mantenha 115-145 palavras quando possivel.\n\n"
            if ultimo_erro else ""
        )
        pedido = pedido_base + ajuste_explicito + json.dumps(contexto, ensure_ascii=False)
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
