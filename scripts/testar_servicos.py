"""Teste minimo dos servicos de IA. Cada fornecedor recebe UMA chamada: 'responde so: ok'.
As chaves vem das variaveis de ambiente (GitHub Secrets) e vao so para o endereco oficial
de cada fornecedor. Nada de chaves e escrito no log."""
import json
import os
import urllib.error
import urllib.request

PEDIDO = "responde so: ok"

TESTES = [
    ("Gemini", "GEMINI_API_KEY", "gemini-3.5-flash-lite"),
    ("Gemini", "GEMINI_API_KEY", "gemini-3.8-flash"),
    ("Gemini", "GEMINI_API_KEY", "gemini-flash-latest"),
    ("OpenRouter", "OPENROUTER_API_KEY", "openrouter/free"),
    ("NVIDIA", "NVIDIA_API_KEY", "nvidia/nemotron-3-super-120b-a12b"),
]


def limpar(texto):
    for nome in ("GEMINI_API_KEY", "OPENROUTER_API_KEY", "NVIDIA_API_KEY"):
        valor = os.environ.get(nome, "")
        if valor:
            texto = texto.replace(valor, "***")
    return texto[:300]


def pedir(url, cabecalhos, corpo):
    req = urllib.request.Request(url, data=json.dumps(corpo).encode(), headers=cabecalhos, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def chamar(fornecedor, chave, modelo):
    if fornecedor == "Gemini":
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"
        cab = {"Content-Type": "application/json", "x-goog-api-key": chave}
        corpo = {"contents": [{"parts": [{"text": PEDIDO}]}]}
        resp = pedir(url, cab, corpo)
        return resp["candidates"][0]["content"]["parts"][0]["text"]
    url = {"OpenRouter": "https://openrouter.ai/api/v1/chat/completions",
           "NVIDIA": "https://integrate.api.nvidia.com/v1/chat/completions"}[fornecedor]
    cab = {"Content-Type": "application/json", "Authorization": f"Bearer {chave}"}
    corpo = {"model": modelo, "messages": [{"role": "user", "content": PEDIDO}], "max_tokens": 20}
    resp = pedir(url, cab, corpo)
    return resp["choices"][0]["message"]["content"]


def main():
    falhas = 0
    for fornecedor, var, modelo in TESTES:
        chave = os.environ.get(var, "")
        if not chave:
            print(f"- {fornecedor} | {modelo}: SEM CHAVE (secret {var} vazio ou em falta)")
            falhas += 1
            continue
        try:
            resposta = chamar(fornecedor, chave, modelo)
            print(f"- {fornecedor} | {modelo}: OK (resposta: {limpar(str(resposta).strip())[:40]!r})")
        except urllib.error.HTTPError as e:
            corpo = e.read().decode("utf-8", "replace")
            print(f"- {fornecedor} | {modelo}: ERRO HTTP {e.code}: {limpar(corpo)}")
            falhas += 1
        except Exception as e:  # noqa: BLE001
            print(f"- {fornecedor} | {modelo}: ERRO: {limpar(repr(e))}")
            falhas += 1
    print(f"Falhas: {falhas} de {len(TESTES)}")
    return 0  # o resultado esta no log; nao falha o fluxo


if __name__ == "__main__":
    raise SystemExit(main())
