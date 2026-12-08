"""Ciclo de texto do dia: Roteirista -> Humanizador -> Conformidade (ate 2 rondas).
Le memoria/tarefas_hoje.json (do CEO). Escreve memoria/guioes/AAAA-MM-DD.json.
Estados: aprovado (pronto para a fase seguinte) ou rejeitado (fica registado em licoes.md)."""
import sys

from agentes.comum import controlo, texto
from agentes.conteudo import conformidade, humanizador, roteirista
from tools import executar_tool

MEM = texto.MEM
SITE = texto.SITE


def produto_da_tarefa(tarefa):
    pid = tarefa.get("produto_id")
    if not pid:
        return None
    for p in texto.ler_json(SITE / "produtos.json", []):
        if isinstance(p, dict) and str(p.get("id")) == str(pid):
            return {"id": str(pid), "titulo": p.get("titulo") or "", "categoria": p.get("categoria") or ""}
    return None


def main():
    if controlo.pausado():
        print("Empresa em PAUSA. Nada feito.")
        return 0
    dia = texto.hoje()
    tarefa = texto.ler_json(MEM / "tarefas_hoje.json", {})
    if tarefa.get("data") != dia:
        print("Sem decisão do CEO para hoje. Nada feito.")
        return 0
    caminho = MEM / "guioes" / f"{dia}.json"
    anterior = texto.ler_json(caminho, {})
    if anterior.get("estado") in ("aprovado", "rejeitado"):
        print(f"Guião de hoje já está {anterior['estado']}. Nada feito.")
        return 0
    produto = produto_da_tarefa(tarefa) if tarefa.get("com_afiliado") else None
    if tarefa.get("com_afiliado") and produto is None:
        tarefa = dict(tarefa, com_afiliado=False)
    feedback, historico = None, []
    for ronda in (1, 2):
        try:
            guiao, m_rot = roteirista.gerar(tarefa, produto, feedback)
            guiao, m_hum, alteracoes = humanizador.humanizar(guiao)
            guiao["storyboard"] = executar_tool(
                "diretor-arte", "video_prep_storyboard", {"guiao": guiao}
            )
            guiao, aprovado, motivos, m_conf, avisos = conformidade.rever(guiao, tarefa, produto)
        except (RuntimeError, ValueError, KeyError, TypeError) as e:
            print(f"Ronda {ronda}: sem resultado ({str(e)[:200]}). Nada guardado.")
            return 0
        historico.append({"ronda": ronda, "aprovado": aprovado, "motivos": motivos})
        if aprovado:
            break
        feedback = motivos
    estado = "aprovado" if aprovado else "rejeitado"
    storyboard = guiao.get("storyboard") if aprovado else None
    texto.gravar_json(caminho, {
        "data": dia, "estado": estado, "pilar": tarefa.get("pilar"), "formato": tarefa.get("formato"),
        "produto_id": produto["id"] if produto else None, "com_afiliado": produto is not None,
        "hora_publicacao": tarefa.get("hora_publicacao"), **guiao,
        "storyboard": storyboard,
        "modelos": {"roteirista": m_rot, "humanizador": m_hum, "conformidade": m_conf},
        "alteracoes_humanizador": alteracoes, "avisos_adicionados": avisos, "rondas": historico,
    })
    if not aprovado:
        with open(MEM / "licoes.md", "a", encoding="utf-8") as f:
            f.write(f"\n- {dia}: guião rejeitado depois de 2 rondas ({'; '.join(motivos)[:200]}).\n")
    print(f"Texto ({estado}) ronda {len(historico)}: {guiao['titulo']} | {texto.contar_palavras(guiao['linhas'])} palavras | modelos: {m_rot} / {m_hum or '-'} / {m_conf or '-'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
