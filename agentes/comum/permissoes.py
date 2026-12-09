"""Matriz de acesso das ferramentas por cargo."""

import re
import unicodedata


_CARGOS = {
    "ceo": "CEO",
    "diretor-conteudo": "Diretor de Conteúdo",
    "roteirista": "Roteirista",
    "diretor-arte": "Diretor de Arte",
    "editor-video": "Editor de Vídeo",
    "gestor-publicacao": "Gestor de Publicação",
    "analista": "Analista",
    "conformidade": "Conformidade",
    "humanizador": "Humanizador",
    "programador": "Programador",
    "diretor-receita": "Diretor de Receita",
    "radar-tendencias-epocas": "Radar de Tendências e Épocas",
    "engenheiro": "Engenheiro",
    "diretor-solucoes": "Diretor de Soluções",
}

_PERMISSOES = {
    "ceo": frozenset({
        "memoria_ler", "memoria_escrever", "memoria_registar_licao",
        "memoria_estado_pausa", "sistema_registar_diario",
    }),
    "diretor-conteudo": frozenset({
        "memoria_ler", "memoria_escrever", "memoria_estado_pausa",
        "video_prep_storyboard",
    }),
    "roteirista": frozenset({"memoria_ler", "memoria_escrever"}),
    "diretor-arte": frozenset({"video_prep_storyboard", "pexels_descarregar_clipes"}),
    "editor-video": frozenset({"video_prep_storyboard", "video_render_gerar", "pexels_descarregar_clipes"}),
    "gestor-publicacao": frozenset({
        "buffer_listar_canais", "buffer_publicar_aprovado",
    }),
    "analista": frozenset({"memoria_ler", "memoria_escrever"}),
    "conformidade": frozenset({"conformidade_validar"}),
    "humanizador": frozenset({"memoria_ler", "memoria_escrever"}),
    "programador": frozenset({"aliexpress_converter"}),
    "diretor-receita": frozenset({"memoria_ler", "memoria_escrever"}),
    "radar-tendencias-epocas": frozenset({"memoria_ler", "memoria_escrever"}),
    "engenheiro": frozenset({"memoria_ler", "memoria_escrever"}),
    "diretor-solucoes": frozenset({
        "memoria_ler", "memoria_registar_licao",
        "memoria_estado_pausa",
    }),
}

_MEMORIA_ESCRITA = {
    "ceo": frozenset({"estrategia.json", "decisoes.md", "tarefas_hoje.json"}),
    "diretor-conteudo": frozenset({"calendario.json"}),
    "roteirista": frozenset({"guioes/"}),
    "diretor-arte": frozenset({"storyboards/"}),
    "editor-video": frozenset({"videos/"}),
    "analista": frozenset({"relatorio.md"}),
    "humanizador": frozenset({"guioes/"}),
    "diretor-receita": frozenset({"receita.json"}),
    "radar-tendencias-epocas": frozenset({"epocas.json"}),
    "engenheiro": frozenset({"tarefas_tecnicas.md"}),
}


def _normalizar(valor):
    texto = unicodedata.normalize("NFKD", str(valor).strip().lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"[\s_]+", "-", texto)


def normalizar_cargo(cargo):
    """Devolve o identificador controlado do cargo ou rejeita o valor."""
    cargo_normalizado = _normalizar(cargo)
    if cargo_normalizado in _CARGOS:
        return cargo_normalizado
    aliases = {
        _normalizar(nome): identificador
        for identificador, nome in _CARGOS.items()
    }
    if cargo_normalizado in aliases:
        return aliases[cargo_normalizado]
    raise ValueError(f"Cargo desconhecido: {cargo}")


def cargos():
    """Devolve os cargos definidos, em formato de apresentação."""
    return {identificador: nome for identificador, nome in _CARGOS.items()}


def permissoes_do_cargo(cargo):
    return _PERMISSOES[normalizar_cargo(cargo)]


def verificar_permissao(cargo, ferramenta):
    """Falha fechada: ferramentas ou cargos não registados são recusados."""
    permitidas = permissoes_do_cargo(cargo)
    if ferramenta not in permitidas:
        nome = _CARGOS[normalizar_cargo(cargo)]
        raise PermissionError(
            f"{nome} não tem permissão para usar {ferramenta}."
        )


def validar_escrita_memoria(cargo, caminho):
    identificador = normalizar_cargo(cargo)
    if not isinstance(caminho, str):
        raise TypeError("O caminho de memória tem de ser texto.")
    caminho_normalizado = caminho.strip().replace("\\", "/")
    if caminho_normalizado.startswith("/"):
        raise PermissionError("O caminho de memória não é permitido.")
    partes = [
        parte for parte in caminho_normalizado.split("/")
        if parte not in ("", ".")
    ]
    if not partes or ".." in partes or ":" in partes[0]:
        raise PermissionError("O caminho de memória não é permitido.")
    relativo = "/".join(partes).lower()
    if relativo.startswith("memoria/"):
        relativo = relativo[len("memoria/"):]
    if not relativo or ".." in relativo.split("/"):
        raise PermissionError("O caminho de memória não é permitido.")
    permitidos = _MEMORIA_ESCRITA.get(identificador, frozenset())
    if not any(
        relativo == permitido
        or (permitido.endswith("/") and relativo.startswith(permitido))
        for permitido in permitidos
    ):
        raise PermissionError(
            f"{_CARGOS[identificador]} não pode escrever neste ficheiro de memória."
        )
