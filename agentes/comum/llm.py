"""Roteador de modelos: Gemini, depois OpenRouter, depois NVIDIA.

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
import os
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
CONFIG = RAIZ / "memoria" / "modelos.json"


def carregar_config(caminho=CONFIG):
    return json.loads(Path(caminho).read_text(encoding="utf-8"))


def _redigir(texto, chaves):
    texto = str(texto)
    for c in chaves:
        if c:
            texto = texto.replace(c, "***")
    return texto


def _pedir(metodo, url, chave, corpo=None, timeout=60):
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


def completar(mensagens, temperatura=0.7, max_tokens=1024, config=None):
    """Devolve (texto, "fornecedor/modelo") ou levanta RuntimeError se todos falharem.

    mensagens: lista de {"role": "system"|"user"|"assistant", "content": "..."}
    """
    cfg = config or carregar_config()
    chaves = [os.environ.get(f["chave"], "") for f in cfg["fornecedores"].values()]
    tentativas = []

    for nome in cfg["ordem"]:
        forn = cfg["fornecedores"].get(nome)
        if not forn:
            continue
        chave = os.environ.get(forn["chave"], "").strip()
        if not chave:
            tentativas.append(f"{nome}: sem chave ({forn['chave']})")
            continue

        for modelo in forn["modelos"]:
            corpo = {
                "model": modelo,
                "messages": mensagens,
                "temperature": temperatura,
                "max_tokens": max_tokens,
            }
            try:
                dados = _pedir("POST", forn["url_base"] + "/chat/completions", chave, corpo)
                texto = dados["choices"][0]["message"]["content"]
                if texto and texto.strip():
                    return texto.strip(), f"{nome}/{modelo}"
                tentativas.append(f"{nome}/{modelo}: resposta vazia")
            except urllib.error.HTTPError as e:
                detalhe = _redigir(e.read().decode("utf-8", "replace")[:200], chaves)
                tentativas.append(f"{nome}/{modelo}: HTTP {e.code} {detalhe}")
                if e.code in (401, 403):
                    break  # chave inválida: salta o fornecedor inteiro
            except Exception as e:  # rede, JSON, tempo esgotado...
                tentativas.append(f"{nome}/{modelo}: {_redigir(e, chaves)}")

    raise RuntimeError("Todos os modelos falharam: " + " | ".join(tentativas))


def descobrir_modelos(fornecedor, config=None):
    """Lista os modelos que o fornecedor oferece agora (para o Diretor de Soluções)."""
    cfg = config or carregar_config()
    forn = cfg["fornecedores"][fornecedor]
    chave = os.environ.get(forn["chave"], "").strip()
    if not chave:
        raise RuntimeError(f"Sem chave {forn['chave']}")
    dados = _pedir("GET", forn["url_base"] + "/models", chave)
    return [m.get("id") for m in dados.get("data", []) if m.get("id")]
