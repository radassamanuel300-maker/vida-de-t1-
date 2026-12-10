"""Registo central de ferramentas e schemas compatíveis com OpenAI Tool Calling."""

from agentes.comum import permissoes
from tools import aliexpress, buffer, conformidade, memoria, pexels, sistema, video_prep, video_render


TOOLS_REGISTRY = {
    "memoria_ler": memoria.ler_memoria,
    "memoria_escrever": memoria.escrever_memoria,
    "memoria_registar_licao": memoria.registar_licao,
    "memoria_estado_pausa": memoria.estado_pausa,
    "aliexpress_converter": aliexpress.aliexpress_converter,
    "conformidade_validar": conformidade.validar_conteudo,
    "buffer_listar_canais": buffer.listar_canais,
    "buffer_publicar_aprovado": buffer.publicar_aprovado,
    "video_prep_storyboard": video_prep.preparar_storyboard,
    "video_render_gerar": video_render.renderizar_video,
    "pexels_descarregar_clipes": pexels.descarregar_clipes,
    "sistema_registar_diario": sistema.registar_diario,
}

TOOLS_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "memoria_ler",
            "description": "Lê um ficheiro relativo à pasta memoria/.",
            "parameters": {
                "type": "object",
                "properties": {"caminho": {"type": "string"}},
                "required": ["caminho"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "memoria_escrever",
            "description": "Escreve texto em memoria/, sem alterar ficheiros protegidos nem PAUSA.",
            "parameters": {
                "type": "object",
                "properties": {
                    "caminho": {"type": "string"},
                    "conteudo": {"type": "string"},
                },
                "required": ["caminho", "conteudo"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "memoria_registar_licao",
            "description": "Acrescenta uma lição operacional sem Secrets.",
            "parameters": {
                "type": "object",
                "properties": {
                    "problema": {"type": "string"},
                    "tentou": {"type": "string"},
                    "funcionou": {"type": "string"},
                    "evitar": {"type": "string"},
                },
                "required": ["problema", "tentou", "funcionou", "evitar"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "memoria_estado_pausa",
            "description": "Verifica se memoria/PAUSA impede a execução.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "aliexpress_converter",
            "description": "Converte os produtos de site/produtos_entrada.txt usando a API oficial.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "conformidade_validar",
            "description": "Aplica o veto determinístico de conformidade ao guião.",
            "parameters": {
                "type": "object",
                "properties": {"conteudo": {"type": "object"}},
                "required": ["conteudo"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "buffer_listar_canais",
            "description": "Lista canais Buffer permitidos: Instagram, TikTok e X.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "buffer_publicar_aprovado",
            "description": "Agenda no Buffer um guião aprovado pela Conformidade, após revalidação e validação do vídeo MP4.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ficheiro": {
                        "type": "string",
                        "description": "Caminho relativo a memoria/, por exemplo guioes/AAAA-MM-DD.json.",
                    },
                    "canal_id": {"type": "string"},
                    "agendado_para": {"type": "string"},
                },
                "required": ["ficheiro", "canal_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "video_prep_storyboard",
            "description": "Prepara quatro blocos visuais verticais para um vídeo de 50 a 55 segundos.",
            "parameters": {
                "type": "object",
                "properties": {"guiao": {"type": "object"}},
                "required": ["guiao"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "video_render_gerar",
            "description": "Renderizes audio pt-BR, eight speech-synced unique visuals, subtitles and an MP4 9:16 for an approved four-block script.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ficheiro": {
                        "type": "string",
                        "description": "Caminho relativo a memoria/, por exemplo guioes/AAAA-MM-DD.json.",
                    },
                    "clipes": {
                        "type": "array",
                        "items": {"type": "object"},
                        "description": "Eight unique local media files, two for each approved speech block, optional.",
                    },
                },
                "required": ["ficheiro"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "pexels_descarregar_clipes",
            "description": "Obtains eight unique visuals from Coverr, Pixabay, Unsplash, Pexels, Openverse, and Wikimedia Commons; keeps credits and requires media in speech blocks 1-3.",
            "parameters": {
                "type": "object",
                "properties": {"guiao": {"type": "object"}},
                "required": ["guiao"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "sistema_registar_diario",
            "description": "Regista um evento operacional sem chaves nem dados pessoais.",
            "parameters": {
                "type": "object",
                "properties": {
                    "evento": {"type": "string"},
                    "resultado": {"type": "string"},
                },
                "required": ["evento", "resultado"],
                "additionalProperties": False,
            },
        },
    },
]


def schemas_para_cargo(cargo):
    permitidas = permissoes.permissoes_do_cargo(cargo)
    return [
        schema for schema in TOOLS_SCHEMAS
        if schema["function"]["name"] in permitidas
    ]


def executar_tool(cargo, nome, argumentos):
    permissoes.verificar_permissao(cargo, nome)
    funcao = TOOLS_REGISTRY.get(nome)
    if funcao is None:
        raise ValueError(f"Ferramenta desconhecida: {nome}")
    if not isinstance(argumentos, dict):
        raise TypeError("Os argumentos da ferramenta têm de ser um objeto.")
    if nome == "memoria_escrever":
        permissoes.validar_escrita_memoria(cargo, argumentos.get("caminho"))
    return funcao(**argumentos)
