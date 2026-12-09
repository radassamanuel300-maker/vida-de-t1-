"""Execução determinística do storyboard pelo cargo Diretor de Arte."""

from agentes.comum import motor


def preparar_storyboard(guiao):
    return motor.executar_ferramenta(
        "diretor-arte",
        "video_prep_storyboard",
        {"guiao": guiao},
    )
