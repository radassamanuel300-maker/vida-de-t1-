"""Humanizador: ajusta a VOZ do guiao sem mudar factos (UMA chamada). Se mexer em numeros, descarta."""
import json

from agentes.comum import motor, texto
from tools.conformidade import contar_frases, tem_numero_ou_medida

SISTEMA_PADRAO = "Voce humaniza em portugues brasileiro natural para brasileiros que vivem em Portugal, sem alterar fatos."

from agentes.conteudo.roteirista import TOM_BLOG  # noqa: E402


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
    if not 115 <= palavras <= 145:
        erros.append(f"foram devolvidas {palavras} palavras; permitido 115 a 145 (folga para 95 a 165)")
    for indice, linha in enumerate(linhas, 1):
        frases = contar_frases(linha)
        if not 2 <= frases <= 4:
            erros.append(f"bloco {indice} tem {frases} frases; permitido 2 a 4")
    antes = texto.numeros(" ".join(guiao["linhas"]) + " " + guiao["legenda"])
    depois = texto.numeros(" ".join(linhas) + " " + legenda)
    if antes != depois and not tem_numero_ou_medida(" ".join(guiao["linhas"]) + " " + guiao["legenda"]):
        erros.append("os numeros originais foram alterados")
    if tem_numero_ou_medida(" ".join([*linhas, legenda])):
        erros.append("foram mantidos precos, moedas, percentagens ou medidas fisicas")
    texto_baixo = (" ".join([*linhas, legenda])).casefold()
    if any(frase in texto_baixo for frase in TOM_BLOG):
        erros.append(
            "tom robotico de blog (ex.: 'primeiro erro comum', 'investir em textos'); "
            "reescreva como brasileiro conversando no Reels, gancho direto e frases curtas"
        )
    if erros:
        raise ValueError("; ".join(erros))
    return d, linhas, legenda


def humanizar(guiao, produto=None):
    try:
        voz = (texto.MEM / "voz.md").read_text(encoding="utf-8")[:2000]
    except OSError:
        voz = ""
    decisao_tematica = " ".join(str(guiao.get(chave) or "") for chave in ("pilar", "formato", "titulo", "gancho")).casefold()
    tema_custos = any(chave in decisao_tematica for chave in ("custo", "comparacao", "comparação", "despesa"))
    pedido_base = (
        "Humanize em portugues brasileiro natural para brasileiros que moram em Portugal, sem acrescentar fatos. Mire 115 a 145 palavras; o limite valido absoluto e 95 a 165. "
        "Mantenha exatamente quatro blocos: Hook, Desenvolvimento, Ponte Comercial para a loja de essenciais em Portugal, Fecho/CTA para tela preta. "
        "Cada bloco deve ter duas ou tres frases curtas e naturais, como brasileiro conversando no Reels: gancho direto na primeira frase. "
        "Proibido tom robotico de blog: nada de 'primeiro erro comum', 'investir em textos', 'neste artigo', 'vale ressaltar' ou listas de artigo. "
        "Preserve a sequencia e os fatos. Contagens T1, 2 tipos, 3 passos e minutos sao permitidas. "
        "Nunca escreva euros, reais, valores monetarios, porcentagens ou medidas, mesmo como exemplo. Nao generalize sobre nacionalidades ou imigracao. "
        "Se houver produto, preserve somente fatos sustentados pelo titulo real do catalogo. Responda apenas JSON com linhas, legenda e alteracoes.\n\n"
    )
    if tema_custos:
        pedido_base += "Como o pilar e custos/comparacao, preserve a comparacao apenas em termos qualitativos, sem cifras, moedas, porcentagens ou medidas; mantenha 115-145 palavras.\n\n"
    ultimo_erro = ""
    for ajuste in range(3):
        ajuste_explicito = (
            "AUTO-AJUSTE: corrija o erro exato acima. Se excedeu 165 palavras ou incluiu numero proibido, "
            "enxugue cada bloco para 2-3 frases curtas e remova todo preco, valor monetario, porcentagem e medida. "
            "Mantenha 115-145 palavras quando possivel.\n\n"
            if ultimo_erro else ""
        )
        pedido = pedido_base + ajuste_explicito + json.dumps({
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
