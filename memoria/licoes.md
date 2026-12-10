# Lições (problema | o que se tentou | o que funcionou | o que evitar)

- `productdetail.get` devolveu título, imagem e comissão, mas não descrição; manter `descricao` como `null` em vez de inventar conteúdo. Intervalo de 5 s e repetição após 10 s permitiram concluir a execução.
- O renderizador grava MP4 em `site/videos/`, mas o workflow atual do site não publica essa pasta; confirmar HTTP 200 antes do Buffer e não assumir que o ciclo diário publica vídeos enquanto os workflows permanecerem intocados.


- 2026-12-09 | GitHub Pages pode falhar transitoriamente no deploy | Adicionadas até 3 tentativas do actions/deploy-pages@v4, com 15 s entre tentativas | O ciclo diário publica site/ diretamente porque o push autenticado com GITHUB_TOKEN não dispara site.yml | Não depender de um workflow separado para publicar alterações geradas pelo próprio Actions.

- 2026-12-09 | O fluxo de teste dos serviços validava modelos mas não consultava Buffer nem propagava falhas ao estado da Action | Adicionada consulta somente de leitura por 	ools.buffer.listar_canais, BUFFER_API_KEY no workflow e código de saída não zero perante falhas | O teste integrado offline valida gerar, renderizar, HEAD 200 e chamada Buffer com serviços simulados | Não considerar a chave Gemini validada até correr o workflow real e ler os resultados sem expor Secrets.

- 2026-12-09 | Execução direta de scripts/testar_servicos.py não incluía a raiz do projeto no sys.path; um timeout de modelo isolado fazia o fornecedor parecer falhado | Inserida a raiz antes dos imports, mantidos timeouts de 90 s no verificador e 60 s no roteador, e avaliado sucesso por fornecedor | Imports diretos e fallback entre modelos agora têm testes offline | Não classificar um fornecedor como indisponível se qualquer modelo desse fornecedor respondeu OK; Buffer continua obrigatório.
- 2026-12-09 | Falha na etapa CEO gerar | gerar | Parou sem repetição automática | O texto do guião não cabe na cena sem ser cortado.

- 2026-12-09 | Guião aprovado com cerca de 100 palavras falhou no desenho porque um cartão de fala não cabia numa única imagem | Redução progressiva da fonte até 28 px e divisão do texto em frames temporais dentro da batida | Teste com Pillow real confirmou todos os frames em 1080x1920 e duração total de 30 s; gerar pode ser repetido no mesmo dia reutilizando a decisão e o guião aprovado | Não tratar uma repetição da decisão diária como bloqueio da etapa de renderização.

- 2026-12-09 | Migracao dos slides para cenas animadas com voz sincronizada | Quatro imagens com zoompan e xfade a 24 fps, legendas agrupadas ate cinco palavras e reserva visual local | Testes offline validam as etapas gerar/publicar e o layout 1080x1920; a execucao com binario ffmpeg real depende de ffmpeg disponivel no ambiente | Nao chamar servicos externos de imagem em testes offline.
- 2026-12-09 | Falha na etapa CEO gerar | gerar | Parou sem repetição automática | Veto da Conformidade: medida por extenso sem fonte verificada; guião com 82 palavras (permitido: 50 a 68)
- 2026-12-09 | Um guiao de teste antigo continuava aprovado no ficheiro apesar de falhar as regras novas | Removidos os artefactos do dia e adicionada revalidacao antes da reutilizacao; regeneracao recebe os motivos do veto | Testes cobrem guiao invalido e --forcar com o encadeamento dos tres cargos | Nunca confiar apenas no estado aprovado guardado num JSON antigo.
- 2026-12-09 | Falha na etapa CEO gerar | gerar | Parou sem repetição automática | A geracao do guiao falhou; o video nao sera renderizado.

- 2026-12-09 | Modelos devolveram resposta vazia com orcamento de tokens curto e o ciclo desistia apos duas rondas | Aumentado max_tokens efetivo para pelo menos 2048, Gemini antecede NVIDIA e o ciclo passa feedback em ate tres tentativas | Testes cobrem limite minimo, ordem, aceita??o de 39 palavras e feedback nas tres rondas | Nao deixar defaults menores numa chamada reduzir o limite minimo comum.
- 2026-12-09 | Falha na etapa CEO publicar | publicar | Parou sem repetição automática | Este guião já foi submetido a este canal.

- 2026-12-09 | Falha de deduplicacao Buffer com guiao diario regenerado | Guardar SHA-256 do texto enviado e URL do MP4 por canal; replay identico devolve ja_submetido como sucesso idempotente | Testes verificam novo hash no mesmo dia, replay sem segunda chamada externa e continuidade nos restantes canais | Nome de ficheiro com data nao identifica uma versao do conteudo.

- 2026-12-09 | Pausa urgente de publicacoes ate aprovacao humana do video | Ficheiros memoria/PAUSA e memoria/PAUSA_PUBLICACAO verificados no CEO e adaptador Buffer | Testes offline confirmam fim limpo sem HEAD/canais/API | Interromper no inicio da etapa para evitar qualquer efeito externo.

- 2026-12-09 | Novo formato curto de Vida de T1 | Pexels v1/videos/search com orientação portrait, créditos guardados na legenda e reserva v1/search/fundo escuro | Mocks verificam pesquisa, download, autorização sem Bearer, créditos, fallback e alinhamento WordBoundary | Nunca imprimir a chave Pexels; manter PAUSA_PUBLICACAO até validação humana do vídeo.
- 2026-12-10 | Falha na etapa CEO gerar | gerar | Parou sem repetição automática | A geracao do guiao falhou; o video nao sera renderizado.

- 2026-12-10 | Di?rio falhou a leitura de mem?ria por byte CP1252 inv?lido; alguns tool calls/respostas vieram vazios | Reparados bytes inv?lidos sem alterar sequ?ncias UTF-8 existentes, adicionado scan UTF-8 estrito e valida??o de estrutura; Gemini agora ? tentado primeiro | Teste cobre todos os ficheiros textuais e fallback de tool call inv?lida | Manter encoding expl?cito nas leituras e n?o aceitar tool_calls apenas por serem truthy.
- 2026-12-10 | Falha na etapa CEO gerar | gerar | Parou sem repeticao automatica | A geracao do guiao falhou; o video nao sera renderizado.

- 2026-12-10 | Diario ocultava mensagem ValueError; Gemini podia devolver JSON fenced ou tool calls com argumentos em objeto | Diagnostico por etapa com Secrets redigidos, parser JSON tolerante e validacao do formato | Teste offline percorre gerar com Gemini simulado, chamada de memoria e JSON Markdown | Nao substituir erro real por apenas o nome da excecao nem aceitar tool_calls sem estrutura valida.
- 2026-12-10 | O endpoint Gemini pode devolver respostas de ferramenta em formatos OpenAI-like diferentes | Define tool_choice=auto, normaliza IDs e argumentos e simplifica schemas Gemini; valida quatro blocos e parse JSON Markdown no ciclo | Cobertura local simula chamada de memoria e geracao aprovada | Confirmar cada passo do tool calling com dados reais antes de o reativar em producao.

- 2026-12-10: guiao rejeitado depois de 3 rondas (falha tecnica em Humanizador: ValueError: Humanizador devolveu estrutura ou contagem de palavras invalida.).
- 2026-12-10 | Falha na etapa CEO gerar | gerar | Parou sem repetição automática | A geracao do guiao falhou; o video nao sera renderizado.
- 2026-12-10 | Falha na etapa CEO gerar | gerar | Parou sem repetição automática | Cada um dos oito visuais precisa durar aproximadamente 5-7 segundos; regenere um roteiro com blocos equilibrados.
- 2026-12-10 | Falha do agente roteirista | chamada ao modelo | Parou sem repetir indefinidamente | Todos os modelos falharam: gemini/gemini-3.5-flash-lite: HTTP 503 [{   "error": {     "code": 503,     "message": "This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.",     "stat
- 2026-12-10 | Falha do agente roteirista | chamada ao modelo | Parou sem repetir indefinidamente | Todos os modelos falharam: gemini/gemini-3.5-flash-lite: HTTP 503 [{   "error": {     "code": 503,     "message": "This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.",     "stat
- 2026-12-10 | Falha na etapa CEO gerar | gerar | Parou sem repetição automática | A geracao do guiao falhou; o video nao sera renderizado.
