"""Testa CADA modelo de memoria/modelos.json com uma chamada curta ('responde so: ok').
Mesmo formato do roteador (agentes/comum/llm.py). As chaves vem dos Secrets e nunca sao escritas."""
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
PEDIDO = "responde só: ok"


def limpar(texto, chaves):
    for c in chaves:
        if c:
            texto = texto.replace(c, "***")
    return texto


def main():
    # Optional visual providers: report presence only; never print credential values.
    for fornecedor, variavel in (
        ("Coverr", "COVERR_API_KEY"),
        ("Pixabay", "PIXABAY_API_KEY"),
        ("Unsplash", "UNSPLASH_ACCESS_KEY"),
        ("Pexels", "PEXELS_API_KEY"),
    ):
        estado = "configurada" if os.environ.get(variavel, "").strip() else "nao configurada (opcional)"
        print(f"Media {fornecedor}: {estado}")
    cfg = json.loads((RAIZ / "memoria" / "modelos.json").read_text(encoding="utf-8"))
    chaves = [os.environ.get(f["chave"], "").strip() for f in cfg["fornecedores"].values()]
    total = fornecedores_falhados = 0
    for nome in cfg["ordem"]:
        forn = cfg["fornecedores"].get(nome)
        if not forn:
            continue
        chave = os.environ.get(forn["chave"], "").strip()
        fornecedor_ok = False
        for modelo in forn["modelos"]:
            total += 1
            if not chave:
                print(f"- {nome} | {modelo}: SEM CHAVE ({forn['chave']} vazio ou em falta)")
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
                    fornecedor_ok = True
                else:
                    print(f"- {nome} | {modelo}: RESPOSTA VAZIA")
            except urllib.error.HTTPError as e:
                detalhe = limpar(e.read().decode("utf-8", "replace"), chaves)[:200].replace("\n", " ")
                print(f"- {nome} | {modelo}: ERRO HTTP {e.code}: {detalhe}")
            except Exception as e:  # noqa: BLE001
                print(f"- {nome} | {modelo}: ERRO: {limpar(repr(e), chaves)[:200]}")
        if not fornecedor_ok:
            fornecedores_falhados += 1
            print(f"- {nome}: FALHA (nenhum modelo do fornecedor respondeu OK)")
    print(
        f"Fornecedores sem modelo OK: {fornecedores_falhados} de {len(cfg['ordem'])} "
        f"(modelos verificados: {total})"
    )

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
        buffer_ok = False
    else:
        buffer_ok = True

    return 0 if fornecedores_falhados == 0 and buffer_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
