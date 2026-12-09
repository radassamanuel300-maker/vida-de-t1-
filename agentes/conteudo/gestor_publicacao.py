"""Operações Buffer pelo cargo Gestor de Publicação."""

from agentes.comum import motor


def listar_canais():
    return motor.executar_ferramenta(
        "gestor-publicacao",
        "buffer_listar_canais",
        {},
    )


def publicar(ficheiro, canal_id):
    return motor.executar_ferramenta(
        "gestor-publicacao",
        "buffer_publicar_aprovado",
        {"ficheiro": ficheiro, "canal_id": canal_id},
    )
