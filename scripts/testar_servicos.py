"""Testa CADA modelo de memoria/modelos.json com uma chamada curta ('responde so: ok').
Mesmo formato do roteador (agentes/comum/llm.py). As chaves vem dos Secrets e nunca sao escritas."""
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PEDIDO = "responde só: ok"


def limpar(texto, chaves):
    for c in chaves:
        if c:
            texto = texto.replace(c, "***")
    return texto


def main():
    cfg = json.loads((RAIZ / "memoria" / "modelos.json").read_text(encoding="utf-8"))
    chaves = [os.environ.get(f["chave"], "").strip() for f in cfg["fornecedores"].values()]
    total = falhas = 0
    for nome in cfg["ordem"]:
        forn = cfg["fornecedores"].get(nome)
        if not forn:
            continue
        chave = os.environ.get(forn["chave"], "").strip()
        for modelo in forn["modelos"]:
            total += 1
            if not chave:
                print(f"- {nome} | {modelo}: SEM CHAVE ({forn['chave']} vazio ou em falta)")
                falhas += 1
                continue
            corpo = {"model": modelo, "messages": [{"role": "user", "content": PEDIDO}], "max_tokens": 300}
            req = urllib.request.Request(
                forn["url_base"] + "/chat/completions",
                data=json.dumps(corpo).encode("utf-8"),
                headers={"Authorization": f"Bearer {chave}", "Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=90) as r:
                    texto = json.loads(r.read().decode("utf-8"))["choices"][0]["message"]["content"]
                if texto and texto.strip():
                    print(f"- {nome} | {modelo}: OK (resposta: {limpar(texto.strip(), chaves)[:40]!r})")
                else:
                    print(f"- {nome} | {modelo}: RESPOSTA VAZIA")
                    falhas += 1
            except urllib.error.HTTPError as e:
                detalhe = limpar(e.read().decode("utf-8", "replace"), chaves)[:200].replace("\n", " ")
                print(f"- {nome} | {modelo}: ERRO HTTP {e.code}: {detalhe}")
                falhas += 1
            except Exception as e:  # noqa: BLE001
                print(f"- {nome} | {modelo}: ERRO: {limpar(repr(e), chaves)[:200]}")
                falhas += 1
    print(f"Falhas: {falhas} de {total}")

    # Consulta apenas as organizações e canais; listar_canais só executa queries.
    try:
        from tools.buffer import listar_canais

        canais = listar_canais()
        ativos = [c for c in canais if not c["desligado"] and not c["bloqueado"]]
        print(f"Buffer: OK ({len(ativos)} canais ativos de {len(canais)} permitidos)")
        for canal in canais:
            estado = "ativo" if not canal["desligado"] and not canal["bloqueado"] else "inativo/bloqueado"
            print(f"- Buffer | {canal['rede']}: {estado}")
    except Exception as e:  # noqa: BLE001
        print(f"Buffer: ERRO: {str(e)[:200]}")
        falhas += 1

    return 1 if falhas else 0


if __name__ == "__main__":
    raise SystemExit(main())
