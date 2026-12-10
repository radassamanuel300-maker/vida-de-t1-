"""Roteador de modelos na ordem configurada em memoria/modelos.json.

Os três falam o mesmo formato (compatível com OpenAI), por isso um só código
serve para todos. Se um modelo falhar (limite diário, modelo retirado, erro
do servidor), passa ao seguinte. Se a chave de um fornecedor for inválida,
salta o fornecedor inteiro. A ordem e os nomes dos modelos estão em
memoria/modelos.json (o Diretor de Soluções atualiza-o).

Regras:
- Chaves só por variáveis de ambiente (Secrets do GitHub). Nunca em logs.
- Nunca enviar chaves nem dados pessoais nos pedidos (os modelos grátis
  podem guardar os prompts). Só guiões e textos públicos.
- Só biblioteca padrão do Python.
"""

import json
import logging
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
CONFIG = RAIZ / "memoria" / "modelos.json"
_LOGGER = logging.getLogger(__name__)


def carregar_config(caminho=CONFIG):
    return json.loads(Path(caminho).read_text(encoding="utf-8"))


def _redigir(texto, chaves):
    texto = str(texto)
    for c in chaves:
        if c:
            texto = texto.replace(c, "***")
    return texto


def _texto_resposta(conteudo):
    if isinstance(conteudo, str):
        return conteudo
    if isinstance(conteudo, list):
        partes = [
            item.get("text", "")
            for item in conteudo
            if isinstance(item, dict) and isinstance(item.get("text"), str)
        ]
        return "".join(partes)
    return ""


def _validar_tool_calls(chamadas):
    if not isinstance(chamadas, list) or not chamadas:
        return False
    for chamada in chamadas:
        if not isinstance(chamada, dict):
            return False
        funcao = chamada.get("function")
        if not isinstance(funcao, dict):
            return False
        if not isinstance(funcao.get("name"), str) or not funcao["name"].strip():
            return False
        if not isinstance(funcao.get("arguments"), str):
            return False
    return True


def _normalizar_tool_calls(resposta):
    chamadas = resposta.get("tool_calls")
    if chamadas is None and isinstance(resposta.get("function_call"), dict):
        chamadas = [{"type": "function", "function": resposta["function_call"]}]
    if chamadas is None:
        return resposta, []
    if not isinstance(chamadas, list):
        return resposta, None
    normalizadas = []
    for indice, chamada in enumerate(chamadas):
        if not isinstance(chamada, dict):
            return resposta, None
        chamada = dict(chamada)
        funcao = chamada.get("function")
        if not isinstance(funcao, dict):
            return resposta, None
        funcao = dict(funcao)
        argumentos = funcao.get("arguments")
        if isinstance(argumentos, dict):
            argumentos = json.dumps(argumentos, ensure_ascii=False)
        if not isinstance(argumentos, str):
            return resposta, None
        funcao["arguments"] = argumentos
        chamada["function"] = funcao
        if not chamada.get("id"):
            chamada["id"] = f"gemini-call-{indice}"
        if not chamada.get("type"):
            chamada["type"] = "function"
        normalizadas.append(chamada)
    normalizada = dict(resposta, tool_calls=normalizadas)
    normalizada.pop("function_call", None)
    return normalizada, normalizadas


def _ferramentas_gemini(ferramentas):
    """Reduz schemas OpenAI ao subconjunto simples usado nos exemplos Gemini."""
    if isinstance(ferramentas, dict):
        return {
            chave: _ferramentas_gemini(valor)
            for chave, valor in ferramentas.items()
            if chave != "additionalProperties"
        }
    if isinstance(ferramentas, list):
        return [_ferramentas_gemini(valor) for valor in ferramentas]
    return ferramentas


def _pedir(metodo, url, chave, corpo=None, timeout=45):
    dados = json.dumps(corpo).encode("utf-8") if corpo is not None else None
    pedido = urllib.request.Request(
        url,
        data=dados,
        method=metodo,
        headers={
            "Authorization": f"Bearer {chave}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(pedido, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _pedir_com_retry(nome, modelo, url, chave, corpo, modelos_404=None):
    """Faz chamada HTTP com retry.
    - Para Gemini: apenas 2 retries de 2s/4s para HTTP 429/503.
    - HTTP 404: NUNCA retry; adiciona modelo a lista de desativacao temporaria.
    - Outros erros: raise imediatamente.
    - modelos_404: set() compartilhado para rastrear modelos que ja retornaram 404 nesta execucao."""
    modelos_404 = modelos_404 or set()
    espera_retries = (2, 4)
    retry = 0
    while True:
        try:
            return _pedir("POST", url, chave, corpo, timeout=45)
        except urllib.error.HTTPError as erro:
            # HTTP 404: desativa modelo imediatamente, nao tenta retry
            if erro.code == 404:
                LOGGER.warning(
                    "Gemini/%s respondeu HTTP 404 (modelo nao disponivel ou desconhecido); modelo desativado para esta executacao.",
                    modelo,
                )
                modelos_404.add(modelo)
                raise  # raise para que o loop do resposta_modelo pule este modelo
            # Para Gemini: retries apenas para 429/503, maximo 2 tentativas
            if nome == "gemini" and erro.code in (429, 503) and retry < len(espera_retries):
                espera = espera_retries[retry]
                retry += 1
                _LOGGER.warning(
                    "Gemini/%s respondeu HTTP %s; nova tentativa %s/2 em %ss",
                    modelo, erro.code, retry, espera,
                )
                time.sleep(espera)
                continue
            # Qualquer outro erro: raise immediately
            raise


def _resposta_modelo(mensagens, temperatura, max_tokens, config, ferramentas=None):
    cfg = config or carregar_config()
    max_tokens = max(2048, int(max_tokens))
    chaves = [os.environ.get(f["chave"], "").strip() for f in cfg["fornecedores"].values()]
    tentativas = []

    for nome in cfg["ordem"]:
        forn = cfg["fornecedores"].get(nome)
        if not forn:
            continue
        chave = os.environ.get(forn["chave"], "").strip()
        if not chave:
            erro = "credencial em falta"
            _LOGGER.warning("Fornecedor %s indisponível: %s", nome, erro)
            tentativas.append(f"{nome}: {erro}")
            continue

        for modelo in forn["modelos"]:
            corpo = {
                "model": modelo,
                "messages": mensagens,
                "temperature": temperatura,
                "max_tokens": max_tokens,
            }
            if ferramentas:
                corpo["tools"] = (
                    _ferramentas_gemini(ferramentas)
                    if nome == "gemini"
                    else ferramentas
                )
                corpo["tool_choice"] = "auto"
            try:
                dados = _pedir_com_retry(
                    nome, modelo, forn["url_base"] + "/chat/completions", chave, corpo
                )
                escolha = dados["choices"][0]
                resposta = escolha["message"]
                if not isinstance(resposta, dict):
                    raise ValueError("resposta do modelo sem mensagem")
                resposta, chamadas = _normalizar_tool_calls(resposta)
                if chamadas is None:
                    raise ValueError("tool_calls do modelo têm formato inválido")
                conteudo = _texto_resposta(resposta.get("content"))
                if chamadas and _validar_tool_calls(chamadas):
                    resposta = dict(resposta)
                    resposta["content"] = conteudo or None
                    return resposta, f"{nome}/{modelo}"
                if conteudo.strip():
                    if ferramentas and escolha.get("finish_reason") == "tool_calls":
                        raise ValueError("O modelo indicou tool_calls mas não devolveu chamadas válidas")
                    resposta = dict(resposta)
                    resposta["content"] = conteudo
                    return resposta, f"{nome}/{modelo}"
                motivo = "resposta vazia"
                if escolha.get("finish_reason") == "length":
                    motivo = "resposta vazia: limite de tokens atingido"
                elif resposta.get("reasoning"):
                    motivo = "resposta sem conteúdo visível após reasoning"
                elif chamadas:
                    motivo = "tool_calls incompletas ou inválidas"
                raise ValueError(motivo)
            except urllib.error.HTTPError as e:
                detalhe = _redigir(e.read().decode("utf-8", "replace")[:200], chaves)
                erro = f"HTTP {e.code} {detalhe}"
                _LOGGER.warning("Falha do fornecedor %s/%s: %s", nome, modelo, erro)
                tentativas.append(f"{nome}/{modelo}: {erro}")
                if e.code in (401, 403):
                    break  # chave inválida: salta o fornecedor inteiro
            except (
                urllib.error.URLError,
                TimeoutError,
                json.JSONDecodeError,
                KeyError,
                IndexError,
                TypeError,
                ValueError,
            ) as e:
                erro = _redigir(e, chaves)
                _LOGGER.warning("Falha do fornecedor %s/%s: %s", nome, modelo, erro)
                tentativas.append(f"{nome}/{modelo}: {erro}")

    raise RuntimeError("Todos os modelos falharam: " + " | ".join(tentativas))


def completar(mensagens, temperatura=0.7, max_tokens=2048, config=None):
    """Devolve (texto, fornecedor/modelo); mantém a interface dos agentes existentes."""
    resposta, fornecedor_modelo = _resposta_modelo(
        mensagens, temperatura, max_tokens, config
    )
    texto = resposta.get("content")
    if not isinstance(texto, str) or not texto.strip():
        raise RuntimeError("O modelo não devolveu texto.")
    return texto.strip(), fornecedor_modelo


def completar_com_ferramentas(
    mensagens, ferramentas, temperatura=0.7, max_tokens=2048, config=None
):
    """Devolve a mensagem OpenAI completa e o fornecedor/modelo que respondeu."""
    if not isinstance(ferramentas, list) or not ferramentas:
        raise ValueError("Indica pelo menos um schema de ferramenta.")
    return _resposta_modelo(
        mensagens,
        temperatura,
        max_tokens,
        config,
        ferramentas=ferramentas,
    )


def descobrir_modelos(fornecedor, config=None):
    """Lista os modelos que o fornecedor oferece agora (para o Diretor de Soluções)."""
    cfg = config or carregar_config()
    forn = cfg["fornecedores"][fornecedor]
    chave = os.environ.get(forn["chave"], "").strip()
    if not chave:
        raise RuntimeError(f"Sem credencial configurada para {fornecedor}")
    dados = _pedir("GET", forn["url_base"] + "/models", chave)
    return [m.get("id") for m in dados.get("data", []) if m.get("id")]
