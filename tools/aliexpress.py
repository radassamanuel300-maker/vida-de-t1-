#!/usr/bin/env python3
"""Programador: converte links normais da AliExpress em links de afiliado.

Fluxo (secção 14.2 do organigrama):
  site/produtos_entrada.txt  ->  limpar link  ->  API da AliExpress
  ->  site/produtos.json  +  memoria/teste_api.md

Regras:
- Segredos só por variáveis de ambiente (Secrets do GitHub). Nunca escritos
  em ficheiros nem em logs (tudo passa por redigir()).
- Nunca abre nem clica nos links de afiliado: valida só pela resposta da API.
- Não guarda preços (o site não mostra preços fixos).
- Só biblioteca padrão do Python: não precisa de instalar nada.

[VERIFICAR] nomes de métodos e campos na documentação atual da AliExpress
Open Platform. Se algo falhar, o erro exato fica em memoria/teste_api.md.
"""

import hashlib
import hmac
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ENTRADA = RAIZ / "site" / "produtos_entrada.txt"
SAIDA = RAIZ / "site" / "produtos.json"
LOG = RAIZ / "memoria" / "teste_api.md"

ENDPOINT = "https://api-sg.aliexpress.com/sync"
LOTE = 20  # links por pedido
INTERVALO_API = 5
ESPERA_API_LIMITES = 10
MAX_TENTATIVAS_API = 4
_ultima_chamada_api = None


# ---------------------------------------------------------------- segredos

def ler_segredos():
    nomes = ["ALIEXPRESS_APP_KEY", "ALIEXPRESS_APP_SECRET", "ALIEXPRESS_TRACKING_ID"]
    valores = {n: os.environ.get(n, "").strip() for n in nomes}
    em_falta = [n for n, v in valores.items() if not v]
    if em_falta:
        raise RuntimeError("Faltam segredos no GitHub: " + ", ".join(em_falta))
    return valores


def redigir(texto, segredos):
    """Remove os segredos de qualquer texto antes de ir para um log."""
    texto = str(texto)
    for valor in segredos.values():
        if valor:
            texto = texto.replace(valor, "***")
    return texto


# ----------------------------------------------------------------- links

def id_produto(url):
    m = re.search(r"/item/(\d+)", url)
    return m.group(1) if m else None


def link_limpo(pid):
    return f"https://pt.aliexpress.com/item/{pid}.html"


def armazem(url):
    """Lê o país de envio (ship_from) dos parâmetros do link, se existir."""
    try:
        query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        ext = query.get("pdp_ext_f", [""])[0]
        return json.loads(ext).get("ship_from")
    except Exception:
        return None


def ler_entrada():
    produtos = {}
    if not ENTRADA.exists():
        return produtos
    for linha in ENTRADA.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#"):
            continue
        campos = [campo.strip() for campo in linha.split("|")]
        url = campos[0]
        pid = id_produto(url)
        if pid and pid not in produtos:
            produtos[pid] = {
                "id": pid,
                "armazem": armazem(url),
                "categoria": campos[1] if len(campos) > 1 else "",
                "destaque": any(campo.casefold() == "quente" for campo in campos[2:]),
            }
    return produtos


def ler_produtos_existentes():
    if not SAIDA.exists():
        return {}
    dados = json.loads(SAIDA.read_text(encoding="utf-8"))
    if not isinstance(dados, list):
        raise ValueError("site/produtos.json deve conter uma lista de produtos")
    return {
        str(produto["id"]): produto
        for produto in dados
        if isinstance(produto, dict) and produto.get("id") is not None
    }


# ------------------------------------------------------------------- API

def assinar(params, segredo):
    """Assinatura HMAC-SHA256 da AliExpress Open Platform."""
    base = "".join(f"{k}{params[k]}" for k in sorted(params))
    return hmac.new(segredo.encode(), base.encode(), hashlib.sha256).hexdigest().upper()


def codigo_erro_api(dados):
    erro = dados.get("error_response") if isinstance(dados, dict) else None
    return erro.get("code") if isinstance(erro, dict) else None


def esperar_intervalo_api():
    global _ultima_chamada_api
    agora = time.monotonic()
    if _ultima_chamada_api is None:
        time.sleep(INTERVALO_API)
    else:
        restante = INTERVALO_API - (agora - _ultima_chamada_api)
        if restante > 0:
            time.sleep(restante)
    _ultima_chamada_api = time.monotonic()


def chamar(metodo, extra, segredos):
    for tentativa in range(MAX_TENTATIVAS_API):
        esperar_intervalo_api()
        params = {
            "app_key": segredos["ALIEXPRESS_APP_KEY"],
            "timestamp": str(int(time.time() * 1000)),
            "sign_method": "sha256",
            "method": metodo,
        }
        params.update(extra)
        params["sign"] = assinar(params, segredos["ALIEXPRESS_APP_SECRET"])
        corpo = urllib.parse.urlencode(params).encode()
        pedido = urllib.request.Request(
            ENDPOINT,
            data=corpo,
            headers={"Content-Type": "application/x-www-form-urlencoded;charset=utf-8"},
        )
        try:
            with urllib.request.urlopen(pedido, timeout=30) as r:
                dados = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            texto = e.read().decode("utf-8", "replace")
            try:
                dados = json.loads(texto)
            except json.JSONDecodeError:
                raise RuntimeError(f"HTTP {e.code}: {redigir(texto, segredos)}") from e
            if codigo_erro_api(dados) == "ApiCallLimit":
                if tentativa + 1 < MAX_TENTATIVAS_API:
                    time.sleep(ESPERA_API_LIMITES)
                    continue
            raise RuntimeError(f"HTTP {e.code}: {redigir(texto, segredos)}") from e
        if codigo_erro_api(dados) == "ApiCallLimit" and tentativa + 1 < MAX_TENTATIVAS_API:
            time.sleep(ESPERA_API_LIMITES)
            continue
        return dados


def achar(obj, chave):
    """Procura uma chave em qualquer nível de um JSON."""
    if isinstance(obj, dict):
        if chave in obj:
            return obj[chave]
        for v in obj.values():
            r = achar(v, chave)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = achar(v, chave)
            if r is not None:
                return r
    return None


def como_lista(x):
    if x is None:
        return []
    return x if isinstance(x, list) else [x]


def erro_da_resposta(dados):
    e = dados.get("error_response")
    if e:
        return json.dumps(dados, ensure_ascii=False)
    return None


def gerar_links(ids, segredos):
    """Devolve {id_produto: link_de_afiliado}."""
    resultado = {}
    for i in range(0, len(ids), LOTE):
        lote = ids[i:i + LOTE]
        urls = [link_limpo(p) for p in lote]
        dados = chamar(
            "aliexpress.affiliate.link.generate",
            {
                "promotion_link_type": "0",
                "source_values": ",".join(urls),
                "tracking_id": segredos["ALIEXPRESS_TRACKING_ID"],
            },
            segredos,
        )
        erro = erro_da_resposta(dados)
        if erro:
            raise RuntimeError("link.generate: " + redigir(erro, segredos))
        links_lote = 0
        for item in como_lista(achar(dados, "promotion_link")):
            if not isinstance(item, dict):
                continue
            origem = item.get("source_value", "")
            link = item.get("promotion_link")
            pid = id_produto(origem)
            if pid and link:
                resultado[pid] = link
                links_lote += 1
        if not links_lote:
            resposta = json.dumps(dados, ensure_ascii=False)
            raise RuntimeError(
                "link.generate: resposta sem links de afiliado: "
                + redigir(resposta, segredos)
            )
    return resultado


def ler_detalhes(ids, segredos):
    """Título, imagem, descrição e comissão (melhor esforço). Não guarda preços."""
    detalhes = {}
    for i in range(0, len(ids), LOTE):
        lote = ids[i:i + LOTE]
        dados = chamar(
            "aliexpress.affiliate.productdetail.get",
            {
                "product_ids": ",".join(lote),
                "target_currency": "EUR",
                "target_language": "PT",
                "country": "PT",
                "tracking_id": segredos["ALIEXPRESS_TRACKING_ID"],
            },
            segredos,
        )
        erro = erro_da_resposta(dados)
        if erro:
            raise RuntimeError("productdetail.get: " + redigir(erro, segredos))
        for p in como_lista(achar(dados, "product")):
            if isinstance(p, dict) and p.get("product_id") is not None:
                detalhes[str(p["product_id"])] = {
                    "titulo": p.get("product_title"),
                    "imagem": p.get("product_main_image_url"),
                    "descricao": p.get("product_description") or p.get("product_desc") or p.get("description"),
                    "comissao": p.get("commission_rate") or p.get("hot_product_commission_rate"),
                }
    return detalhes


def contar_encomendas(segredos):
    """Encomendas dos últimos 30 dias (melhor esforço). Devolve nº ou texto de erro."""
    fim = datetime.now(timezone.utc)
    inicio = fim - timedelta(days=30)
    fmt = "%Y-%m-%d %H:%M:%S"
    dados = chamar(
        "aliexpress.affiliate.order.list",
        {
            "start_time": inicio.strftime(fmt),
            "end_time": fim.strftime(fmt),
            "status": "Payment Completed",
            "page_no": "1",
            "page_size": "50",
            "fields": "paid_amount,finished_amount,order_id,commission_rate",
        },
        segredos,
    )
    erro = erro_da_resposta(dados)
    if erro:
        raise RuntimeError("order.list: " + redigir(erro, segredos))
    total = achar(dados, "total_record_count")
    return int(total) if total is not None else 0


# ------------------------------------------------------------------- main

def escrever_log(linhas):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    agora = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    LOG.write_text(f"# Teste da API da AliExpress ({agora})\n\n" + "\n".join(linhas) + "\n",
                   encoding="utf-8")


def main():
    log = []
    try:
        segredos = ler_segredos()
    except RuntimeError as e:
        escrever_log([f"- ERRO: {e}"])
        print(f"ERRO: {e}")
        return 1

    produtos = ler_entrada()
    log.append(f"- Links lidos de site/produtos_entrada.txt: {len(produtos)}")
    if not produtos:
        escrever_log(log + ["- Nada para converter."])
        print("Nada para converter.")
        return 0

    ids = list(produtos)
    existentes = ler_produtos_existentes()
    sucesso = False

    # 1) Título, imagem, descrição e comissão (opcional)
    try:
        detalhes = ler_detalhes(ids, segredos)
        log.append(f"- Detalhes lidos: {len(detalhes)} de {len(ids)}")
    except Exception as e:
        detalhes = {}
        log.append(f"- Aviso ao ler detalhes (continua sem eles): {redigir(e, segredos)}")

    # 2) Links de afiliado (essencial, mesmo que os detalhes falhem)
    try:
        links = gerar_links(ids, segredos)
        log.append(f"- Links de afiliado gerados: {len(links)} de {len(ids)}")
        sucesso = len(links) > 0
    except Exception as e:
        links = {}
        log.append(f"- ERRO ao gerar links: {redigir(e, segredos)}")

    # 3) Encomendas dos últimos 30 dias (opcional)
    try:
        n = contar_encomendas(segredos)
        log.append(f"- Encomendas nos últimos 30 dias: {n}")
    except Exception as e:
        log.append(f"- Aviso ao ler encomendas (continua sem elas): {redigir(e, segredos)}")

    # 4) Escrever site/produtos.json (só produtos com link de afiliado)
    saida = []
    for pid in ids:
        if pid not in links:
            continue
        d = detalhes.get(pid, {})
        categoria = produtos[pid].get("categoria") or existentes.get(pid, {}).get("categoria", "")
        saida.append({
            "id": pid,
            "titulo": d.get("titulo"),
            "imagem": d.get("imagem"),
            "descricao": d.get("descricao"),
            "comissao": d.get("comissao"),
            "armazem": produtos[pid].get("armazem"),
            "categoria": categoria,
            "destaque": produtos[pid].get("destaque", False),
            "link_afiliado": links[pid],
        })
    if saida:
        from tools.sistema import atualizar_produtos

        atualizar_produtos(saida)
        log.append(f"- site/produtos.json atualizado com {len(saida)} produto(s).")
    else:
        log.append("- site/produtos.json não foi alterado (nenhum link gerado).")

    escrever_log(log)
    print("\n".join(log))
    return 0 if sucesso else 1


def aliexpress_converter():
    """Executa a conversão já aprovada a partir de site/produtos_entrada.txt."""
    resultado = main()
    if resultado != 0:
        raise RuntimeError("A conversão falhou; consultar memoria/teste_api.md.")
    return {"exit_code": resultado}


if __name__ == "__main__":
    sys.exit(main())
