"""Renderização pelo cargo Editor de Vídeo, sem permissão para publicar."""

from agentes.comum import motor


def renderizar(ficheiro):
    return motor.executar_ferramenta(
        "editor-video",
        "video_render_gerar",
        {"ficheiro": ficheiro},
    )
