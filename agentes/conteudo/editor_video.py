"""Renderização pelo cargo Editor de Vídeo, sem permissão para publicar."""

from agentes.comum import motor


def renderizar(ficheiro, clipes=None):
    argumentos = {"ficheiro": ficheiro}
    if clipes is not None:
        argumentos["clipes"] = clipes
    return motor.executar_ferramenta(
        "editor-video",
        "video_render_gerar",
        argumentos,
    )
