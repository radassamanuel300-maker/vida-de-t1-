"""Execução de agentes com Skills, Tool Calling e permissões fail-closed."""

import json
import logging
from pathlib import Path

from agentes.comum import controlo, llm, permissoes
from tools import executar_tool, schemas_para_cargo


RAIZ = Path(__file__).resolve().parents[2]
_LOGGER = logging.getLogger(__name__)
_MAX_INTERACOES = 8


def carregar_skill(cargo):
    identificador = permissoes.normalizar_cargo(cargo)
    caminho = RAIZ / "skills" / identificador / "SKILL.md"
    if not caminho.is_file():
        raise FileNotFoundError(f"Skill obrigatória não encontrada: {caminho}")
    return caminho.read_text(encoding="utf-8")


def _registar_falha(cargo, etapa, erro):
    from tools.memoria import registar_licao

    registar_licao(
        f"Falha do agente {cargo}",
        etapa,
        "Parou sem repetir indefinidamente",
        str(erro)[:240],
    )


def _mensagem_resultado(valor):
    return json.dumps(valor, ensure_ascii=False, default=str)


def _argumentos_tool(valor):
    if isinstance(valor, dict):
        return valor
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError("Os argumentos da ferramenta não são um objeto JSON.")
    try:
        dados = json.loads(valor)
    except json.JSONDecodeError:
        from agentes.comum.texto import extrair_json

        dados = extrair_json(valor)
    if not isinstance(dados, dict):
        raise ValueError("Os argumentos da ferramenta têm de ser um objeto JSON.")
    return dados


def executar_ferramenta(cargo, nome, argumentos):
    """Executa uma ferramenta determinística com as mesmas proteções do motor."""
    if controlo.pausado():
        raise RuntimeError("Empresa em PAUSA; nenhuma ferramenta foi executada.")
    return executar_tool(cargo, nome, argumentos)


def executar_agente(
    cargo,
    mensagens,
    temperatura=0.7,
    max_tokens=2048,
    max_interacoes=_MAX_INTERACOES,
):
    """Executa um agente e só lhe expõe as ferramentas permitidas ao seu cargo."""
    if controlo.pausado():
        raise RuntimeError("Empresa em PAUSA; nenhum agente foi executado.")
    if not isinstance(mensagens, list) or not mensagens:
        raise ValueError("Indica pelo menos uma mensagem para o agente.")
    if not isinstance(max_interacoes, int) or max_interacoes < 1:
        raise ValueError("max_interacoes tem de ser um inteiro positivo.")

    identificador = permissoes.normalizar_cargo(cargo)
    skill = carregar_skill(identificador)
    schemas = schemas_para_cargo(identificador)
    conversa = [
        {
            "role": "system",
            "content": (
                "Segue a Skill do teu cargo. Usa apenas as ferramentas apresentadas; "
                "as permissões são aplicadas também pelo executor.\n\n" + skill
            ),
        },
        *mensagens,
    ]
    falhas_ferramenta = 0

    for _ in range(max_interacoes):
        try:
            resposta, fornecedor_modelo = llm.completar_com_ferramentas(
                conversa,
                schemas,
                temperatura=temperatura,
                max_tokens=max_tokens,
            )
        except RuntimeError as exc:
            _registar_falha(identificador, "chamada ao modelo", exc)
            raise

        chamadas = resposta.get("tool_calls") or []
        if not chamadas:
            conteudo = resposta.get("content")
            if not isinstance(conteudo, str) or not conteudo.strip():
                erro = RuntimeError("O agente terminou sem texto nem chamadas de ferramentas.")
                _registar_falha(identificador, "resposta final", erro)
                raise erro
            return conteudo.strip(), fornecedor_modelo

        conversa.append({
            "role": "assistant",
            "content": resposta.get("content") or "",
            "tool_calls": chamadas,
        })
        for indice, chamada in enumerate(chamadas):
            identificador_chamada = str(chamada.get("id") or f"call-{indice}")
            funcao = chamada.get("function") or {}
            nome = funcao.get("name")
            try:
                argumentos = _argumentos_tool(funcao.get("arguments"))
                resultado = executar_tool(identificador, nome, argumentos)
                saida = {"ok": True, "resultado": resultado}
            except (
                json.JSONDecodeError,
                PermissionError,
                ValueError,
                TypeError,
                AttributeError,
                FileNotFoundError,
                RuntimeError,
            ) as exc:
                falhas_ferramenta += 1
                _LOGGER.warning(
                    "Ferramenta recusada/falhada para %s (%s): %s",
                    identificador,
                    nome,
                    str(exc)[:240],
                )
                if falhas_ferramenta >= 3:
                    _registar_falha(identificador, "três falhas de ferramenta", exc)
                    raise RuntimeError(
                        f"O agente {identificador} parou após três falhas de ferramenta."
                    ) from exc
                saida = {"ok": False, "erro": str(exc)[:400]}
            conversa.append({
                "role": "tool",
                "tool_call_id": identificador_chamada,
                "content": _mensagem_resultado(saida),
            })

    erro = RuntimeError(
        f"O agente {identificador} atingiu o limite de {max_interacoes} interações."
    )
    _registar_falha(identificador, "limite de Tool Calling", erro)
    raise erro
