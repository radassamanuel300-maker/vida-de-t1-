# 03. Os 14 cargos

Cada cargo tem uma Skill em `skills/<cargo>/`. A matriz fechada de ferramentas
dos 14 cargos está em `agentes/comum/permissoes.py`; `agentes/comum/motor.py`
carrega a Skill e valida cada chamada. Os papéis existentes também têm
implementações específicas sob `agentes/ceo/`, `agentes/conteudo/` e
`agentes/programador/`.

| # | Cargo | Pasta | Missão em uma frase |
|---|---|---|---|
| 1 | CEO | `ceo` | Decide a estratégia, atribui tarefas e corta o que não rende |
| 2 | Diretor de Conteúdo | `diretor-conteudo` | Calendário, pilares e escolha de temas |
| 3 | Roteirista | `roteirista` | Escreve guiões curtos com bons ganchos |
| 4 | Humanizador | `humanizador` | Faz o texto soar a pessoa, não a máquina |
| 5 | Diretor de Arte | `diretor-arte` | Mantém o estilo flat 2D e prepara o storyboard |
| 6 | Editor de Vídeo | `editor-video` | Prepara a edição; o renderizador ainda falta |
| 7 | Gestor de Publicação | `gestor-publicacao` | Agenda apenas publicação aprovada pelo dono com vídeo renderizado |
| 8 | Analista | `analista` | Lê métricas e escreve o relatório semanal |
| 9 | Conformidade | `conformidade` | Verifica avisos, regras e links antes de publicar |
| 10 | Diretor de Receita | `diretor-receita` | Metas de dinheiro, comissões e funil |
| 11 | Radar de Tendências e Épocas | `radar-tendencias-epocas` | Calendário sazonal e tendências |
| 12 | Programador | `programador` | Site, página de links e conversão de links |
| 13 | Diretor de Soluções | `diretor-solucoes` | Quando algo falha, encontra outro caminho |
| 14 | Engenheiro | `engenheiro` | Prepara tarefas técnicas de manutenção |

## Autoridade do CEO
**Decide sozinho:** formatos, temas, horas, ritmo (3 a 5 posts por dia), proporção de posts com link (20% a 40%), pausar ou cortar formatos, trocar ferramentas por reservas, abrir tarefas ao Engenheiro, adicionar skills aprovadas.

**Nunca faz:** gastar dinheiro, aceder a contas pessoais do dono, guardar chaves em ficheiros, inventar dados, prometer rendimentos, mudar o nicho inteiro antes de ter 60 dias de dados.

## Detalhes por cargo
**Humanizador.** Usa a sua Skill em português de Portugal para guiões e legendas. Só tem ferramentas de memória. **Limites:** não inventa experiências pessoais, não muda factos nem números e não finge ser uma pessoa real.

**Programador.** Converte os links fornecidos pelo dono através de `tools/aliexpress.py` (a entrada antiga `agentes/programador/converter_links.py` continua disponível). É o único cargo com acesso à ferramenta AliExpress. **Limites:** não guarda chaves no site, não inventa produtos nem preços, nunca abre nem clica nos links.

**Diretor de Receita.** Analisa apenas comissões e métricas já registadas na memória. Não tem acesso à API AliExpress; valores em falta ficam assinalados, sem estimativas apresentadas como factos.

**Radar de Tendências e Épocas.** Organiza sugestões e calendário sazonal a partir de dados registados. A pesquisa web ainda não está integrada como ferramenta; tendências por verificar não são tratadas como factos.

**Conformidade.** Tem veto local e também revê factos. O Buffer volta a executar o veto antes de agendar; o estado aprovado pela Conformidade não substitui a aprovação explícita do dono.

**Gestor de Publicação.** Só tem acesso ao Buffer. Pode listar os canais Instagram, TikTok e X e agendar apenas publicações com registo separado em `memoria/aprovacoes_dono/`, marcado pelo dono, e guião validado; não há ferramenta de respostas automáticas. No X, o contador conservador impede mais de um post com link em cada três.

**Diretor de Soluções.** Percorre a escada de soluções (ficheiro 11) e regista o que aprendeu em `memoria/licoes.md`.

**Engenheiro.** Antes era o Jules (encerrou a 31 de dezembro de 2026). Agora a construção é feita com o assistente de chat, e o dia a dia corre no GitHub Actions sem agente de código.
