"""Prepara um storyboard 2D vertical; não renderiza nem publica vídeo."""


def preparar_storyboard(guiao):
    if not isinstance(guiao, dict):
        raise TypeError("O guião tem de ser um objeto.")
    linhas = [str(l).strip() for l in guiao.get("linhas", []) if str(l).strip()]
    if len(linhas) != 4:
        raise ValueError("O storyboard precisa exatamente dos quatro blocos do guião.")

    blocos = (
        (0, 13, "Gancho visual comparativo, respeitoso e sem estereótipos."),
        (13, 26, "Mostra uma dica prática para viver num T1."),
        (26, 39, "Ponte transparente para a loja de essenciais em Portugal."),
        (39, 50, "Fecho falado que prepara o ecrã preto final."),
    )
    intervalos = tuple((indice, indice + 1) for indice in range(4))
    batidas = []
    for (inicio, fim, visual), (indice_inicio, indice_fim) in zip(blocos, intervalos):
        trecho = linhas[indice_inicio:indice_fim] or [linhas[-1]]
        batidas.append({
            "inicio_segundos": inicio,
            "fim_segundos": fim,
            "visual": visual,
            "fala": trecho,
            "formato": "9:16",
            "estilo": "flat 2D",
            "personagem": "Mikey",
        })

    return {
        "duracao_segundos": 55,
        "formato": "9:16",
        "estilo": "flat 2D",
        "personagem": "Mikey",
        "batidas": batidas,
        "aviso_afiliado": bool(guiao.get("com_afiliado")),
        "titulo": str(guiao.get("titulo") or ""),
    }
