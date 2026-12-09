# 02. O dia a dia da empresa

Este é o ciclo completo suportado pelo código. O workflow diário existente foi
preservado e ainda não está ligado às etapas de vídeo e publicação.

## Ciclo diário
1. O **CEO** lê a memória e os resultados de ontem.
2. O CEO consulta a memória e regista a decisão do dia.
3. O **Diretor de Conteúdo** organiza o tema e o formato.
4. O **Roteirista** escreve o guião (20 a 30 segundos, gancho nos 2 primeiros segundos).
5. O **Humanizador** revê o texto para soar natural, sem mudar factos.
6. O **Diretor de Arte** prepara quatro batidas visuais 9:16, com cerca de 30 segundos.
7. A **Conformidade** veta números não verificados, preços, alegações pessoais e falta de avisos.
8. O **Editor de Vídeo** gera voz pt-PT, legendas e MP4 vertical 9:16 em `site/videos/`; associa o URL ao guião sem alterar o texto aprovado.
9. O **Gestor de Publicação** só agenda depois de o CEO confirmar HTTP 200 para o MP4. O Buffer volta a validar a Conformidade, aplica a deduplicação e, no X, limita links a um em cada três posts.
10. A memória e as lições são atualizadas (`memoria/`).
11. Se um passo falhar três vezes, regista a lição e pára esse passo; não repete indefinidamente.

## Etapas disponíveis
`python agentes/ceo/ceo.py --etapa gerar` decide o dia, cria o guião e
renderiza o vídeo. `--etapa publicar` confirma o URL público e agenda no
Buffer; `--etapa tudo` executa ambas. Sem `--etapa`, o workflow atual mantém
o comportamento anterior e só executa a decisão do CEO. O deploy atual do
site também não inclui `site/videos/`, pelo que a publicação depende de um
MP4 que esteja realmente acessível por HTTPS.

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
Não aprova posts nem cria ficheiros diários. As tarefas pontuais de contas,
identidade e alojamento público ficam em `PENDENTE_HUMANO.md`.
