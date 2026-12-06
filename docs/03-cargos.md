# 03. Os 14 cargos

Cada cargo tem uma pasta de código em `agentes/<cargo>/` e uma pasta de skills em `skills/<cargo>/`. Hoje só existem `agentes/programador/` (conversão de links) e `agentes/comum/` (roteador de modelos).

| # | Cargo | Pasta | Missão em uma frase |
|---|---|---|---|
| 1 | CEO | `ceo` | Decide a estratégia, atribui tarefas e corta o que não rende |
| 2 | Diretor de Conteúdo | `diretor_conteudo` | Calendário, pilares e escolha de produtos |
| 3 | Roteirista | `roteirista` | Escreve guiões curtos com bons ganchos |
| 4 | Humanizador | `humanizador` | Faz o texto soar a pessoa, não a máquina |
| 5 | Diretor de Arte | `diretor_arte` | Mantém o estilo flat 2D e cria as cenas |
| 6 | Editor de Vídeo | `editor_video` | Monta e exporta o vídeo |
| 7 | Gestor de Publicação | `gestor_publicacao` | Repõe a fila do Buffer e respeita limites |
| 8 | Analista | `analista` | Lê métricas e escreve o relatório semanal |
| 9 | Conformidade | `conformidade` | Verifica avisos, regras e links antes de publicar |
| 10 | Diretor de Receita | `diretor_receita` | Metas de dinheiro, comissões e funil |
| 11 | Radar de Tendências e Épocas | `radar` | Calendário sazonal e tendências |
| 12 | Programador | `programador` | Site, página de links e conversão de links |
| 13 | Diretor de Soluções | `diretor_solucoes` | Quando algo falha, encontra outro caminho |
| 14 | Engenheiro | (o repositório todo) | Constrói e corrige código |

## Autoridade do CEO
**Decide sozinho:** formatos, temas, horas, ritmo (3 a 5 posts por dia), proporção de posts com link (20% a 40%), pausar ou cortar formatos, trocar ferramentas por reservas, abrir tarefas ao Engenheiro, adicionar skills aprovadas.

**Nunca faz:** gastar dinheiro, aceder a contas pessoais do dono, guardar chaves em ficheiros, inventar dados, prometer rendimentos, mudar o nicho inteiro antes de ter 60 dias de dados.

## Detalhes por cargo
**Humanizador.** Usa a skill `humanizer` da comunidade mais uma skill própria para português de Portugal. Aplica-se a guiões, legendas e textos do site. **Limites:** não inventa experiências pessoais, não muda factos, preços, nomes nem links, não esconde que o conteúdo é feito com IA onde a plataforma ou a lei exigem, não finge ser uma pessoa real.

**Programador.** Constrói o site estático (início, links, produtos, sobre, aviso de afiliado) e converte os links de produtos em links de afiliado. **Limites:** não guarda chaves no site, não inventa produtos nem preços, mostra os links de afiliado como a AliExpress os dá.

**Diretor de Receita.** Lê as encomendas pela API e mostra comissão confirmada, pendente e levantável. Calcula tudo por script, nunca de cabeça.

**Radar de Tendências e Épocas.** Prepara conteúdo e tema do site para cada época, com o prazo de entrega em primeiro lugar (ficheiro 09). Deixa cerca de 20% do calendário livre para tendências do momento.

**Conformidade.** É a última barreira antes da fila: confirma que o link é o gerado pela API, que o aviso de afiliado aparece e que o texto não promete o que não deve.

**Diretor de Soluções.** Percorre a escada de soluções (ficheiro 11) e regista o que aprendeu em `memoria/licoes.md`.

**Engenheiro.** Antes era o Jules (encerrou a 31 de dezembro de 2026). Agora a construção é feita com o assistente de chat, e o dia a dia corre no GitHub Actions sem agente de código.
