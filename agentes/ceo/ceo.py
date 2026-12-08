"""CEO (decisao diaria). Corre primeiro; escreve memoria/tarefas_hoje.json.

Le so dados publicos (estrategia, registo, produtos do site). Pede ao modelo UMA
decisao em JSON e valida-a no codigo: o modelo sugere, as regras da Carta do CEO
decidem. Se o modelo falhar, usa uma decisao de reserva (a empresa nao para).
Nao inventa precos, descontos nem resultados. Nao escreve chaves.
"""
import json
import random
import re
import sys
from pathlib import Path

from agentes.comum import controlo, motor

RAIZ = Path(__file__).resolve().parents[2]
MEM = RAIZ / "memoria"
SITE = RAIZ / "site"
SKILL = RAIZ / "skills" / "ceo" / "SKILL.md"
CABECALHO = "| data | modelo | pilar | formato | produto | afiliado |\n|---|---|---|---|---|---|\n"

ESTRATEGIA_PADRAO = {
    "pilares": ["custos", "casa pequena", "cozinhar para um", "dicas", "achados"],
    "formatos": ["lista de 3 dicas", "comparação de custos", "antes e depois", "pergunta e resposta", "mini história do Mikey", "achado do dia"],
    "proporcao_afiliado": [0.2, 0.4],
    "posts_por_dia": 3,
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
        '"hora_publicacao" ("HH:MM"), "nota" (uma frase). Não inventes preços, descontos nem resultados.\n\n'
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
    with open(ficheiro, "a", encoding="utf-8") as f:
        f.write(linha)


def main():
    if controlo.pausado():
        print("Empresa em PAUSA (existe memoria/PAUSA). Nada feito.")
        return 0
    from datetime import datetime, timezone
    dia = datetime.now(timezone.utc).date()
    estrategia = ler_json(MEM / "estrategia.json", ESTRATEGIA_PADRAO)
    for k, v in ESTRATEGIA_PADRAO.items():
        estrategia.setdefault(k, v)
    historico, prods = ultimos_registos(10), produtos()
    if historico and historico[-1]["data"] == dia.isoformat():
        print("O CEO já decidiu hoje (" + dia.isoformat() + "). Nada feito.")
        return 0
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


if __name__ == "__main__":
    sys.exit(main())
