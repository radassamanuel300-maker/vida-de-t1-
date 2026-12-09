"""Cliente mínimo da API GraphQL do Buffer; sem respostas ou interações automáticas."""

import json
import hashlib
import os
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

from tools.conformidade import validar_conteudo
from tools.memoria import MEMORIA, ler_memoria


RAIZ = Path(__file__).resolve().parents[1]
ENDPOINT = "https://api.buffer.com"
_SERVICOS_PERMITIDOS = {"instagram", "tiktok", "twitter"}
_QUERY_ORGS = "query { account { organizations { id } } }"
_QUERY_CANAIS = """
query ListChannels($input: ChannelsInput!) {
  channels(input: $input) {
    id
    name
    service
    isDisconnected
    isLocked
    organizationId
  }
}
"""
_MUTATION_POST = """
mutation CreatePost($input: CreatePostInput!) {
  createPost(input: $input) { __typename }
}
"""


def _publicacao_pausada():
    return (MEMORIA / "PAUSA").exists() or (MEMORIA / "PAUSA_PUBLICACAO").exists()


def _token():
    token = os.environ.get("BUFFER_API_KEY", "").strip()
    if not token:
        raise RuntimeError("Credencial do Buffer não configurada.")
    return token


def _redigir(texto, token):
    return str(texto).replace(token, "[REDACTED]") if token else str(texto)


def _graphql(query, variables=None):
    token = _token()
    payload = {"query": query}
    if variables is not None:
        payload["variables"] = variables
    request = urllib.request.Request(
        ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detalhe = _redigir(exc.read().decode("utf-8", "replace"), token)
        raise RuntimeError(f"Buffer GraphQL HTTP {exc.code}: {detalhe}") from exc
    except (OSError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Falha ao contactar Buffer: {_redigir(exc, token)}") from exc
    if not isinstance(data, dict):
        raise RuntimeError("Buffer devolveu uma resposta GraphQL inválida.")
    if data.get("errors"):
        detalhe = _redigir(json.dumps(data["errors"], ensure_ascii=False), token)
        raise RuntimeError("Buffer GraphQL: " + detalhe)
    resultado = data.get("data")
    if not isinstance(resultado, dict):
        raise RuntimeError("Buffer devolveu dados GraphQL num formato inválido.")
    return resultado


def listar_canais():
    if _publicacao_pausada():
        return []
    conta = _graphql(_QUERY_ORGS).get("account")
    if not isinstance(conta, dict):
        raise RuntimeError("Buffer não devolveu a conta autenticada.")
    organizacoes = conta.get("organizations")
    if not isinstance(organizacoes, list):
        raise RuntimeError("Buffer devolveu uma lista de organizações inválida.")
    canais = []
    for organizacao in organizacoes:
        if not isinstance(organizacao, dict):
            raise RuntimeError("Buffer devolveu uma organização inválida.")
        organizacao_id = organizacao.get("id")
        if not organizacao_id:
            continue
        resposta = _graphql(
            _QUERY_CANAIS,
            {"input": {"organizationId": organizacao_id}},
        )
        lista_canais = resposta.get("channels")
        if not isinstance(lista_canais, list):
            raise RuntimeError("Buffer devolveu uma lista de canais inválida.")
        for canal in lista_canais:
            if not isinstance(canal, dict):
                raise RuntimeError("Buffer devolveu um canal inválido.")
            if canal.get("service") not in _SERVICOS_PERMITIDOS:
                continue
            canais.append({
                "id": canal.get("id"),
                "nome": canal.get("name"),
                "rede": canal.get("service"),
                "desligado": bool(canal.get("isDisconnected")),
                "bloqueado": bool(canal.get("isLocked")),
                "organizacao_id": canal.get("organizationId"),
            })
    return canais


def _normalizar_caminho_guiao(caminho):
    if not isinstance(caminho, str):
        raise TypeError("O caminho do guião tem de ser texto.")
    caminho_guiao = caminho.strip().replace("\\", "/")
    if caminho_guiao.startswith("memoria/"):
        caminho_guiao = caminho_guiao[len("memoria/"):]
    partes = caminho_guiao.split("/")
    if (
        not caminho_guiao.startswith("guioes/")
        or any(parte in ("", ".", "..") or ":" in parte for parte in partes)
        or not caminho_guiao.lower().endswith(".json")
    ):
        raise PermissionError("Só se pode agendar um guião JSON dentro de memoria/guioes/.")
    return caminho_guiao


def _ler_publicacao_aprovada(caminho):
    caminho_guiao = _normalizar_caminho_guiao(caminho)
    dados = json.loads(ler_memoria(caminho_guiao))
    if not isinstance(dados, dict) or dados.get("estado") != "aprovado":
        raise PermissionError("Só se pode agendar um guião aprovado pela Conformidade.")
    if not isinstance(dados.get("storyboard"), dict):
        raise PermissionError("O guião aprovado não tem o storyboard 9:16 obrigatório.")
    validacao = validar_conteudo(dados, dados.get("com_afiliado"))
    if not validacao["aprovado"]:
        raise PermissionError(
            "Veto da Conformidade: " + "; ".join(validacao["motivos"])
        )
    return dados


def _link_afiliado(produto_id):
    produtos = json.loads((RAIZ / "site" / "produtos.json").read_text(encoding="utf-8"))
    produto = next(
        (p for p in produtos if str(p.get("id")) == str(produto_id)),
        None,
    )
    link = str((produto or {}).get("link_afiliado") or "")
    parsed = urlparse(link)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("O produto aprovado não tem um link HTTPS da API.")
    return link


def _ler_contagem_x():
    caminho = MEMORIA / "publicacoes.json"
    if not caminho.exists():
        return {"x_total": 0, "x_com_link": 0, "submissoes": []}
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    if not isinstance(dados, dict):
        raise ValueError("memoria/publicacoes.json tem formato inválido.")
    submissoes = dados.get("submissoes", [])
    if not isinstance(submissoes, list) or not all(
        isinstance(registo, dict) for registo in submissoes
    ):
        raise ValueError("A lista de submissões Buffer tem formato inválido.")
    return {
        "x_total": int(dados.get("x_total", 0)),
        "x_com_link": int(dados.get("x_com_link", 0)),
        "submissoes": submissoes,
    }


def calcular_hash_publicacao(texto, video_url):
    """Hash estável da versão efetivamente enviada ao canal."""
    conteudo = json.dumps(
        [str(texto).strip(), str(video_url).strip()],
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(conteudo).hexdigest()


def _reservar_publicacao(ficheiro, canal, rede, com_link, hash_conteudo):
    caminho = MEMORIA / "publicacoes.json"
    dados = _ler_contagem_x()
    if any(
        registo.get("canal_id") == canal
        and registo.get("hash_conteudo") == hash_conteudo
        for registo in dados["submissoes"]
    ):
        return None
    if rede == "twitter":
        if com_link and (dados["x_com_link"] + 1) / (dados["x_total"] + 1) > (1 / 3):
            raise PermissionError("Limite do X: no máximo um post com link em cada três.")
        dados["x_total"] += 1
        if com_link:
            dados["x_com_link"] += 1
    dados["submissoes"].append({
        "ficheiro": ficheiro,
        "canal_id": canal,
        "rede": rede,
        "estado": "pendente",
        "hash_conteudo": hash_conteudo,
    })
    caminho.write_text(json.dumps(dados, indent=2) + "\n", encoding="utf-8")
    return len(dados["submissoes"]) - 1


def _confirmar_publicacao(indice):
    caminho = MEMORIA / "publicacoes.json"
    dados = _ler_contagem_x()
    dados["submissoes"][indice]["estado"] = "agendado"
    caminho.write_text(json.dumps(dados, indent=2) + "\n", encoding="utf-8")


def publicar_aprovado(ficheiro, canal_id, agendado_para=None):
    """Agenda um vídeo já revisto; revalida o texto e nunca cria respostas."""
    if _publicacao_pausada():
        return {"agendado": False, "pausado": True, "estado": "pausado"}
    identificador_ficheiro = _normalizar_caminho_guiao(ficheiro)
    aprovado = _ler_publicacao_aprovada(ficheiro)
    video_url = str(aprovado.get("url_video") or "")
    parsed_video = urlparse(str(video_url))
    if (
        parsed_video.scheme.lower() != "https"
        or not parsed_video.netloc
        or parsed_video.username
        or parsed_video.password
        or parsed_video.query
        or parsed_video.fragment
        or not parsed_video.path.lower().endswith(".mp4")
    ):
        raise ValueError(
            "O guião aprovado precisa de um URL HTTPS público de vídeo MP4 renderizado."
        )

    canal = next((c for c in listar_canais() if c["id"] == canal_id), None)
    if canal is None or canal["desligado"] or canal["bloqueado"]:
        raise ValueError("Canal Buffer inexistente, desligado ou bloqueado.")
    rede = canal["rede"]
    com_link = bool(aprovado.get("com_afiliado"))
    texto = str(aprovado.get("legenda") or "").strip()
    if rede == "twitter" and com_link:
        link = _link_afiliado(aprovado.get("produto_id"))
        if link not in texto:
            texto = (texto + "\n" + link).strip()

    data = datetime.now(timezone.utc) + timedelta(minutes=10)
    if agendado_para:
        data = datetime.fromisoformat(str(agendado_para).replace("Z", "+00:00"))
        if data.tzinfo is None:
            raise ValueError("A data de agendamento tem de incluir fuso horário.")
    if data <= datetime.now(timezone.utc):
        raise ValueError("A data de agendamento tem de ser futura.")

    metadados = {rede: {"isAiGenerated": True}}
    if rede == "instagram":
        metadados[rede].update({"type": "reel", "shouldShareToFeed": True})
    entrada = {
        "channelId": canal_id,
        "text": texto,
        "assets": [{"video": {"url": str(video_url)}}],
        "aiAssisted": True,
        "metadata": metadados,
        "mode": "customScheduled",
        "schedulingType": "automatic",
        "dueAt": data.astimezone(timezone.utc).isoformat(),
    }
    hash_conteudo = calcular_hash_publicacao(texto, video_url)
    submissao = _reservar_publicacao(
        identificador_ficheiro, canal_id, rede, com_link, hash_conteudo
    )
    if submissao is None:
        return {
            "agendado": True,
            "idempotente": True,
            "rede": rede,
            "estado": "ja_submetido",
            "hash_conteudo": hash_conteudo,
        }
    resultado = _graphql(_MUTATION_POST, {"input": entrada})
    acao = resultado.get("createPost") or {}
    if acao.get("__typename") != "PostActionSuccess":
        raise RuntimeError(
            "Buffer recusou a publicação: " + str(acao.get("__typename") or "resposta inválida")
        )
    _confirmar_publicacao(submissao)
    return {
        "agendado": True,
        "rede": rede,
        "data": entrada["dueAt"],
        "estado": acao["__typename"],
        "hash_conteudo": hash_conteudo,
    }
