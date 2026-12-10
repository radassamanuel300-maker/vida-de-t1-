"""Ciclo de texto do dia: Roteirista -> Humanizador -> Conformidade (ate 3 rondas).
Le memoria/tarefas_hoje.json (do CEO). Escreve memoria/guioes/AAAA-MM-DD.json.
Estados: aprovado (pronto para a fase seguinte) ou rejeitado (fica registado em licoes.md)."""
import os
import re
import sys

from agentes.comum import controlo, llm, texto
from agentes.conteudo import conformidade, diretor_arte, humanizador, roteirista
from tools.conformidade import validar_conteudo

MEM = texto.MEM
SITE = texto.SITE
_SECRETS = (
    "ALIEXPRESS_APP_KEY", "ALIEXPRESS_APP_SECRET", "ALIEXPRESS_TRACKING_ID",
    "GEMINI_API_KEY", "OPENROUTER_API_KEY", "NVIDIA_API_KEY",
    "BUFFER_API_KEY", "PEXELS_API_KEY",
)


def _diagnostico_erro(exc):
    valores = [os.environ.get(nome, "").strip() for nome in _SECRETS]
    detalhe = llm._redigir(str(exc), valores)
    detalhe = " ".join(detalhe.split())
    return detalhe[:240] or "sem detalhe"


def produto_da_tarefa(tarefa):
    pid = tarefa.get("produto_id")
    if not pid:
        return None
    for p in texto.ler_json(SITE / "produtos.json", []):
        if isinstance(p, dict) and str(p.get("id")) == str(pid):
            return {"id": str(pid), "titulo": p.get("titulo") or "", "categoria": p.get("categoria") or ""}
    return None


def _motivos_revalidacao(guiao, tarefa):
    if not isinstance(guiao, dict) or guiao.get("estado") != "aprovado":
        return ["o guiao anterior nao esta aprovado"]
    motivos_compatibilidade = []
    if guiao.get("idioma") != "pt-BR":
        motivos_compatibilidade.append("o guiao anterior nao esta identificado como portugues brasileiro (pt-BR)")
    linhas_guiao = guiao.get("linhas")
    texto_guiao = " ".join(str(linha) for linha in linhas_guiao) if isinstance(linhas_guiao, list) else ""
    marcadores_pt_pt = re.findall(
        r"\b(?:subscr(?:eva|e|ever)|morada|ecr[aã]|telem[oó]vel|autocarro|comboio|frigor[ií]fico|c[oó]modos)\b",
        texto_guiao.casefold(),
    )
    if len(set(marcadores_pt_pt)) >= 2:
        motivos_compatibilidade.append("o guiao anterior contem vocabulario pt-PT incompatível com a voz pt-BR")
    try:
        motivos = conformidade.verificar_codigo(guiao)
        veto = validar_conteudo(guiao, bool(tarefa.get("com_afiliado")))
        motivos.extend(veto["motivos"])
    except (KeyError, TypeError, ValueError) as exc:
        return [f"nao foi possivel revalidar o guiao anterior: {type(exc).__name__}"]
    return list(dict.fromkeys(motivos_compatibilidade + motivos))


def main(forcar=False):
    if controlo.pausado():
        print("Empresa em PAUSA. Nada feito.")
        return 0
    dia = texto.hoje()
    tarefa = texto.ler_json(MEM / "tarefas_hoje.json", {})
    if tarefa.get("data") != dia:
        print("Sem decisao do CEO para hoje. Nada feito.")
        return 1
    caminho = MEM / "guioes" / f"{dia}.json"
    anterior = texto.ler_json(caminho, {})
    produto = produto_da_tarefa(tarefa) if tarefa.get("com_afiliado") else None
    if tarefa.get("com_afiliado") and produto is None:
        tarefa = dict(tarefa, com_afiliado=False)

    feedback = None
    if forcar:
        feedback = ["Regenerar do zero; nao reutilizar as falas anteriores."]
    elif caminho.is_file():
        feedback = _motivos_revalidacao(anterior, tarefa)
        esperado_id = produto["id"] if produto else None
        if bool(anterior.get("com_afiliado")) != bool(produto) or anterior.get("produto_id") != esperado_id:
            feedback.append("o produto associado ja nao corresponde a decisao e ao catalogo atuais")
        if not feedback:
            print(f"Guiao de {dia} aprovado e revalidado; a reutilizar.")
            return 0
        print(f"Guiao de {dia} invalido; vou regenerar: {'; '.join(feedback)[:240]}")

    historico = []
    guiao = None
    aprovado, motivos = False, []
    m_rot = m_hum = m_conf = ""
    alteracoes, avisos = [], []
    for ronda in range(1, 4):
        etapa = "Roteirista"
        try:
            guiao, m_rot = roteirista.gerar(tarefa, produto, feedback)
            etapa = "Humanizador"
            guiao_roteirista = guiao
            try:
                guiao, m_hum, alteracoes = humanizador.humanizar(guiao_roteirista, produto)
            except Exception as erro_humanizador:
                reserva = dict(guiao_roteirista)
                if conformidade.verificar_codigo(reserva):
                    raise
                veto_reserva = validar_conteudo(reserva, bool(tarefa.get("com_afiliado")))
                if not veto_reserva["aprovado"]:
                    raise ValueError("Humanizador falhou (" + _diagnostico_erro(erro_humanizador) + "); reserva do Roteirista reprovada: " + "; ".join(veto_reserva["motivos"])) from erro_humanizador
                guiao = reserva
                m_hum = "reserva-roteirista"
                alteracoes = ["Humanizador falhou; usado guiao do Roteirista aprovado na Conformidade."]
            etapa = "Diretor de Arte / storyboard"
            guiao["storyboard"] = diretor_arte.preparar_storyboard(guiao)
            etapa = "Conformidade"
            guiao, aprovado, motivos, m_conf, avisos = conformidade.rever(guiao, tarefa, produto)
        except Exception as exc:
            detalhe = _diagnostico_erro(exc)
            motivos = [f"falha tecnica em {etapa}: {type(exc).__name__}: {detalhe}"]
            historico.append({"ronda": ronda, "aprovado": False, "motivos": motivos})
            feedback = motivos
            print(
                f"Ronda {ronda}/3: falha tecnica em {etapa} "
                f"({type(exc).__name__}): {detalhe}; vou tentar novamente."
            )
            continue
        historico.append({"ronda": ronda, "aprovado": aprovado, "motivos": motivos})
        if aprovado:
            break
        feedback = motivos
    if guiao is None:
        print("As tres rondas falharam antes de produzir um guiao.")
        return 1
    estado = "aprovado" if aprovado else "rejeitado"
    storyboard = guiao.get("storyboard") if aprovado else None
    texto.gravar_json(caminho, {
        "data": dia, "estado": estado, "pilar": tarefa.get("pilar"), "formato": tarefa.get("formato"),
        "produto_id": produto["id"] if produto else None, "com_afiliado": produto is not None,
        "hora_publicacao": tarefa.get("hora_publicacao"), **guiao,
        "storyboard": storyboard,
        "modelos": {"roteirista": m_rot, "humanizador": m_hum, "conformidade": m_conf},
        "alteracoes_humanizador": alteracoes, "avisos_adicionados": avisos, "rondas": historico,
        "idioma": "pt-BR",
    })
    if not aprovado:
        with open(MEM / "licoes.md", "a", encoding="utf-8") as ficheiro:
            ficheiro.write(f"\n- {dia}: guiao rejeitado depois de 3 rondas ({'; '.join(motivos)[:200]}).\n")
    print(f"Texto ({estado}) ronda {len(historico)}: {guiao['titulo']} | {texto.contar_palavras(guiao['linhas'])} palavras | modelos: {m_rot} / {m_hum or '-'} / {m_conf or '-'}")
    return 0 if aprovado else 1


if __name__ == "__main__":
    sys.exit(main())
