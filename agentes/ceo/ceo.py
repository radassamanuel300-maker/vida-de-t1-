"""CEO (decisao diaria). Corre primeiro; escreve memoria/tarefas_hoje.json.

Le so dados publicos (estrategia, registo, produtos do site). Pede ao modelo UMA
decisao em JSON e valida-a no codigo: o modelo sugere, as regras da Carta do CEO
decidem. Se o modelo falhar, usa uma decisao de reserva (a empresa nao para).
Nao inventa precos, descontos nem resultados. Nao escreve chaves.
"""
import argparse
import json
import random
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from agentes.comum import controlo, motor

MEM = RAIZ / "memoria"
SITE = RAIZ / "site"
SKILL = RAIZ / "skills" / "ceo" / "SKILL.md"
CABECALHO = "| data | modelo | pilar | formato | produto | afiliado |\n|---|---|---|---|---|---|\n"

ESTRATEGIA_PADRAO = {
    "pilares": ["custos", "casa pequena", "cozinhar para um", "dicas", "achados"],
    "formatos": ["lista de 3 dicas", "comparação de custos", "antes e depois", "pergunta e resposta", "mini história do Mikey", "achado do dia"],
    "proporcao_afiliado": [0.2, 0.4],
    "posts_por_dia": 3,
    "temas": ["Portugal vs Brasil sem inventar precos", "2 tipos de imigrantes, com respeito e sem generalizacoes", "erros de quem monta o primeiro T1"],
}


def ler_json(caminho, padrao):
    try:
        return json.loads(Path(caminho).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return padrao


def cauda(caminho, n):
    try:
        return Path(caminho).read_text(encoding="utf-8")[-n:]
    except OSError:
        return ""


def ultimos_registos(n=10):
    try:
        linhas = (MEM / "registo_diario.md").read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    linhas = [l for l in linhas if l.startswith("|") and not l.startswith("| data") and not l.startswith("|---")]
    regs = []
    for l in linhas[-n:]:
        c = [x.strip() for x in l.strip("|").split("|")]
        if len(c) >= 6:
            regs.append(dict(zip(["data", "modelo", "pilar", "formato", "produto", "afiliado"], c)))
    return regs


def produtos():
    dados = ler_json(SITE / "produtos.json", [])
    return [
        {"id": str(p.get("id")), "titulo": (p.get("titulo") or "")[:90], "categoria": p.get("categoria") or "", "destaque": bool(p.get("destaque"))}
        for p in dados
        if isinstance(p, dict) and str(p.get("link_afiliado") or "").startswith("https://")
    ]


def extrair_json(texto):
    texto = re.sub(r"```(?:json)?", "", texto or "")
    ini, fim = texto.find("{"), texto.rfind("}")
    if ini < 0 or fim <= ini:
        raise ValueError("sem JSON na resposta")
    return json.loads(texto[ini:fim + 1])


def escolher_produto(prods, recentes, preferido=None):
    ids = [p["id"] for p in prods]
    if not ids:
        return None
    if preferido in ids and preferido not in recentes[-3:]:
        return preferido
    livres = [p for p in prods if p["id"] not in recentes[-3:]] or prods
    quentes = [p for p in livres if p["destaque"]]
    return random.choice(quentes or livres)["id"]


def validar(dec, estrategia, prods, historico):
    pilares, formatos = estrategia["pilares"], estrategia["formatos"]
    pilar = dec.get("pilar") if dec.get("pilar") in pilares else random.choice(pilares)
    formato = dec.get("formato") if dec.get("formato") in formatos else random.choice(formatos)
    if historico and pilar == historico[-1]["pilar"] and formato == historico[-1]["formato"]:
        pilar = pilares[(pilares.index(pilar) + 1) % len(pilares)]  # nunca repetir ontem igual
    hora = dec.get("hora_publicacao")
    if not (isinstance(hora, str) and re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", hora)):
        hora = "18:00"
    recentes = [r["produto"] for r in historico if r["produto"] not in ("", "-")]
    quer_afiliado = bool(dec.get("com_afiliado"))
    janela = historico[-10:]
    if len(janela) >= 5:  # regra da Carta: 20% a 40% de posts com link
        parte = sum(1 for r in janela if r["afiliado"] == "sim") / len(janela)
        lo, hi = estrategia["proporcao_afiliado"]
        if parte >= hi:
            quer_afiliado = False
        elif parte < lo:
            quer_afiliado = True
    produto = None
    if quer_afiliado and prods:
        produto = escolher_produto(prods, recentes, str(dec.get("produto_id") or ""))
    return {
        "pilar": pilar,
        "formato": formato,
        "ideia": str(dec.get("ideia") or "")[:300],
        "produto_id": produto,
        "com_afiliado": produto is not None,
        "hora_publicacao": hora,
        "nota": str(dec.get("nota") or "")[:300],
    }


def reserva(estrategia, prods, historico, dia):
    n = sum(1 for _ in historico) + dia.toordinal()
    dec = {"pilar": estrategia["pilares"][n % len(estrategia["pilares"])],
           "formato": estrategia["formatos"][n % len(estrategia["formatos"])],
           "ideia": "", "com_afiliado": False, "nota": "decisão de reserva (modelo indisponível)"}
    return validar(dec, estrategia, prods, historico)


def pedir_ao_modelo(estrategia, prods, historico, dia):
    sistema = SKILL.read_text(encoding="utf-8") if SKILL.exists() else "És o CEO de um canal sobre viver num T1 em Portugal."
    contexto = {
        "data": dia.isoformat(),
        "estrategia": estrategia,
        "ultimos_dias": historico[-7:],
        "produtos_disponiveis": prods[:30],
        "licoes_recentes": cauda(MEM / "licoes.md", 1500),
    }
    pedido = (
        "Decide o conteúdo de HOJE. Responde SÓ com um objeto JSON, sem texto à volta, com as chaves: "
        '"pilar" (um dos pilares), "formato" (um dos formatos), "ideia" (uma frase), '
        '"produto_id" (id de produtos_disponiveis ou null), "com_afiliado" (true/false), '
        '"hora_publicacao" ("HH:MM"), "nota" (uma frase). Escolhe um tema de estrategia.temas: Portugal vs Brasil sem inventar precos; 2 tipos de imigrantes com respeito; erros de quem monta o primeiro T1. Nao inventes precos, descontos nem resultados.\n\n'
        + json.dumps(contexto, ensure_ascii=False)
    )
    texto, modelo = motor.executar_agente(
        "ceo",
        [{"role": "system", "content": sistema}, {"role": "user", "content": pedido}],
        temperatura=0.8, max_tokens=700,
    )
    return extrair_json(texto), modelo


def registar(dia, modelo, dec):
    ficheiro = MEM / "registo_diario.md"
    if not ficheiro.exists():
        ficheiro.write_text(CABECALHO, encoding="utf-8")
    linha = f"| {dia.isoformat()} | {modelo} | {dec['pilar']} | {dec['formato']} | {dec['produto_id'] or '-'} | {'sim' if dec['com_afiliado'] else 'nao'} |\n"
    existentes = ficheiro.read_text(encoding="utf-8").splitlines(keepends=True)
    restantes = [item for item in existentes if not item.startswith(f"| {dia.isoformat()} |")]
    ficheiro.write_text("".join(restantes) + linha, encoding="utf-8")


def _data_utc():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).date()


def _decidir(forcar=False):
    if controlo.pausado():
        print("Empresa em PAUSA (existe memoria/PAUSA). Nada feito.")
        return 0
    dia = _data_utc()
    estrategia = ler_json(MEM / "estrategia.json", ESTRATEGIA_PADRAO)
    for k, v in ESTRATEGIA_PADRAO.items():
        estrategia.setdefault(k, v)
    historico, prods = ultimos_registos(50), produtos()
    hoje = dia.isoformat()
    try:
        licoes = (MEM / "licoes.md").read_text(encoding="utf-8")
    except OSError:
        licoes = ""
    falhou_hoje = any(linha.startswith(f"- {hoje}:") and "falha" in linha.casefold() for linha in licoes.splitlines())
    decisao_hoje = next((registro for registro in reversed(historico) if registro["data"] == hoje), None)
    if decisao_hoje and not falhou_hoje:
        print("O CEO ja decidiu hoje (" + hoje + "); reutilizo a decisao.")
        return 0
    if falhou_hoje:
        historico = [registro for registro in historico if registro["data"] != hoje]
        print("A run anterior de hoje falhou; vou escolher uma nova decisao.")
    origem, modelo = "modelo", ""
    try:
        bruto, modelo = pedir_ao_modelo(estrategia, prods, historico, dia)
        dec = validar(bruto, estrategia, prods, historico)
        controlo.registar_sucesso()
    except (RuntimeError, ValueError, KeyError, TypeError) as e:
        origem, modelo = "reserva", "reserva"
        dec = reserva(estrategia, prods, historico, dia)
        controlo.registar_falha(str(e))
        print("Modelo indisponível, usei a decisão de reserva: " + str(e)[:300])
    dec.update({"data": dia.isoformat(), "modelo": modelo, "origem": origem})
    (MEM / "tarefas_hoje.json").write_text(json.dumps(dec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    registar(dia, modelo, dec)
    print(f"CEO ({origem}, {modelo}): pilar={dec['pilar']} | formato={dec['formato']} | produto={dec['produto_id']} | afiliado={dec['com_afiliado']} | hora={dec['hora_publicacao']}")
    return 0


def _ficheiro_guiao_hoje():
    from datetime import datetime, timezone

    dia = datetime.now(timezone.utc).date().isoformat()
    return dia, MEM / "guioes" / f"{dia}.json"


def gerar(forcar=False):
    if controlo.pausado():
        print("Empresa em PAUSA (existe memoria/PAUSA). Nada feito.")
        return 0
    resultado = _decidir(forcar=forcar)
    if resultado != 0:
        return resultado

    # Uma decisão do mesmo dia pode ser reutilizada para reparar guião/vídeo
    # sem criar uma segunda decisão nem duplicar a linha do registo diário.
    from agentes.conteudo import ciclo, editor_video

    resultado_texto = ciclo.main(forcar=forcar)
    if resultado_texto != 0:
        raise RuntimeError("A geracao do guiao falhou; o video nao sera renderizado.")
    dia, ficheiro = _ficheiro_guiao_hoje()
    if not ficheiro.is_file():
        raise RuntimeError(f"O ciclo não criou o guião de {dia}.")
    dados = ler_json(ficheiro, {})
    if not isinstance(dados, dict) or dados.get("estado") != "aprovado":
        raise RuntimeError(f"O guião de {dia} não foi aprovado pela Conformidade.")
    resultado_clipes = motor.executar_ferramenta(
        "diretor-arte", "pexels_descarregar_clipes", {"guiao": dados}
    )
    from tools.pexels import incorporar_resultado

    clipes = resultado_clipes.get("clipes", [])
    dados = incorporar_resultado(dados, resultado_clipes)
    dados.pop("clipes_pexels", None)
    dados.pop("visuais", None)
    ficheiro.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    resultado_video = editor_video.renderizar(f"guioes/{dia}.json", clipes)
    print(f"Vídeo ({dia}): {resultado_video['url_video']}")
    return 0


def verificar_mp4_http_200(url_video):
    parsed = urlparse(str(url_video))
    if (
        parsed.scheme.lower() != "https"
        or not parsed.netloc
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or not parsed.path.lower().endswith(".mp4")
    ):
        raise ValueError("O vídeo tem de usar HTTPS público e terminar em .mp4.")
    pedido = urllib.request.Request(str(url_video), method="HEAD")
    try:
        with urllib.request.urlopen(pedido, timeout=20) as resposta:
            estado = resposta.getcode()
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"A verificação do MP4 devolveu HTTP {exc.code}.") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"Não foi possível verificar o MP4: {exc}") from exc
    if estado != 200:
        raise RuntimeError(f"A verificação do MP4 devolveu HTTP {estado}.")
    return estado


def publicar():
    if controlo.pausado() or (MEM / "PAUSA_PUBLICACAO").exists():
        print("Publicação em pausa (existe memoria/PAUSA ou memoria/PAUSA_PUBLICACAO). Nada feito.")
        return 0
    from agentes.conteudo import gestor_publicacao
    from tools.video_render import url_video_para_guiao

    dia, ficheiro = _ficheiro_guiao_hoje()
    if not ficheiro.is_file():
        raise FileNotFoundError(f"Não existe guião para publicar em {dia}.")
    dados = ler_json(ficheiro, {})
    if not isinstance(dados, dict) or dados.get("estado") != "aprovado":
        raise PermissionError(f"O guião de {dia} não está aprovado pela Conformidade.")
    video_url = str(dados.get("url_video") or "")
    esperado = url_video_para_guiao(dados, f"guioes/{dia}.json")
    if video_url != esperado:
        raise ValueError("A URL do vídeo não corresponde ao vídeo gerado para este guião.")

    estado_http = verificar_mp4_http_200(video_url)
    print(f"MP4 confirmado: HTTP {estado_http}")
    canais = [
        canal for canal in gestor_publicacao.listar_canais()
        if not canal["desligado"] and not canal["bloqueado"]
    ]
    if not canais:
        raise RuntimeError("Não há canais Buffer ativos e permitidos para publicar.")
    for canal in canais:
        resultado = gestor_publicacao.publicar(f"guioes/{dia}.json", canal["id"])
        if resultado.get("pausado"):
            print("Publicação em pausa no Buffer. Nada feito.")
            return 0
        if resultado.get("idempotente") or resultado.get("estado") == "ja_submetido":
            print(
                f"Aviso Buffer ({canal['rede']}): esta versão já foi submetida; "
                "a continuar para os restantes canais."
            )
            continue
        print(f"Buffer ({canal['rede']}): {resultado['estado']}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Executa etapas do ciclo Vida de T1.")
    parser.add_argument(
        "--etapa",
        choices=("tudo", "gerar", "publicar"),
        help="Etapa a executar. Sem esta opção mantém-se a decisão CEO usada pelo workflow atual.",
    )
    parser.add_argument(
        "--forcar",
        action="store_true",
        help="Reutiliza a decisão do dia e tenta gerar guião/vídeo novamente.",
    )
    args = parser.parse_args(argv)
    if args.forcar and args.etapa != "gerar":
        parser.error("--forcar only applies to --etapa gerar.")
    if args.etapa is None:
        return _decidir()
    try:
        if args.etapa == "gerar":
            return gerar(forcar=args.forcar)
        if args.forcar:
            parser.error("--forcar só se aplica a --etapa gerar.")
        if args.etapa == "publicar":
            return publicar()
        resultado = gerar()
        return publicar() if resultado == 0 else resultado
    except (RuntimeError, ValueError, OSError, TypeError) as exc:
        from tools.memoria import registar_licao

        registar_licao(
            f"Falha na etapa CEO {args.etapa}",
            args.etapa,
            "Parou sem repetição automática",
            str(exc),
        )
        print(f"Etapa {args.etapa} falhou: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
