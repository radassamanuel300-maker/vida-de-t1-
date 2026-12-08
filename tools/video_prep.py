"""Prepara um storyboard 2D vertical; não renderiza nem publica vídeo."""


def preparar_storyboard(guiao):
    if not isinstance(guiao, dict):
        raise TypeError("O guião tem de ser um objeto.")
    linhas = [str(l).strip() for l in guiao.get("linhas", []) if str(l).strip()]
    if len(linhas) < 4:
        raise ValueError("O storyboard precisa de pelo menos quatro linhas de guião.")

    blocos = (
        (0, 6, "Gancho visual; Mikey entra em cena."),
        (6, 14, "Apresenta a situação do T1 com uma ação simples."),
        (14, 24, "Mostra a dica ou ideia principal em animação flat 2D."),
        (24, 30, "Fecha com convite transparente; sem urgência falsa."),
    )
    intervalos = ((0, 1), (1, 2), (2, len(linhas) - 1), (len(linhas) - 1, len(linhas)))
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
        "duracao_segundos": 30,
        "formato": "9:16",
        "estilo": "flat 2D",
        "personagem": "Mikey",
        "batidas": batidas,
        "aviso_afiliado": bool(guiao.get("com_afiliado")),
        "titulo": str(guiao.get("titulo") or ""),
    }
