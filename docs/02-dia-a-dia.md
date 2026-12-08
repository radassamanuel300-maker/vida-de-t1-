# 02. O dia a dia da empresa

Este é o ciclo pretendido. O workflow diário existente não foi alterado nesta refatoração.

## Todos os dias (automático, no GitHub Actions)
1. O **CEO** lê a memória e os resultados de ontem.
2. O CEO consulta a memória e regista a decisão do dia.
3. O **Diretor de Conteúdo** organiza o tema e o formato.
4. O **Roteirista** escreve o guião (20 a 30 segundos, gancho nos 2 primeiros segundos).
5. O **Humanizador** revê o texto para soar natural, sem mudar factos.
6. O **Diretor de Arte** prepara quatro batidas visuais 9:16, com cerca de 30 segundos.
7. A **Conformidade** veta números não verificados, preços, alegações pessoais e falta de avisos.
8. O **Editor de Vídeo** ainda precisa de um renderizador MP4 para concluir o ficheiro.
9. O dono revê cada guião e regista a aprovação em `memoria/aprovacoes_dono/`; só então o **Gestor de Publicação** pode agendá-lo no Buffer, se tiver vídeo HTTPS associado. No X, no máximo um post com link em cada três.
10. A memória e as lições são atualizadas (`memoria/`).
11. Se um passo falhar três vezes, regista a lição e pára esse passo; não repete indefinidamente.

## Todos os domingos
1. O **Analista** escreve o relatório semanal (10 linhas).
2. O **Diretor de Receita** calcula comissão confirmada, pendente e levantável e compara com a meta.
3. O **Radar de Tendências e Épocas** atualiza o calendário.
4. O **CEO** decide: repetir, cortar ou testar, e regista a razão em `memoria/DECISOES.md`.

## Regras de decisão do CEO
- A métrica principal é **cliques no link**. Depois pedidos e comissões.
- Um formato só é avaliado depois de **10 publicações**.
- Os 25% melhores formatos recebem mais publicações, os 25% piores são cortados.
- Uma experiência nova por semana, durante pelo menos 14 dias.
- Nenhum vídeo parecido com os dos últimos 7 dias: varia guião, imagem e ritmo.

## O que o dono faz
Rever os guiões do dia e criar um registo separado em
`memoria/aprovacoes_dono/` para cada publicação que aprovar. O registo tem
de indicar `aprovado_pelo_dono: true` e o caminho do guião. Um estado
“aprovado” pela Conformidade não substitui esta decisão humana. O workflow
diário ainda não agenda no Buffer; a publicação também depende de um MP4
renderizado e de um URL HTTPS.
