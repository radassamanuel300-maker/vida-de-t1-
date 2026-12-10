# Decisões (data | decisão | alternativas | motivo)

2026-12-05 | Construir o repositório com o assistente de chat, porque o Jules encerra a 31/12/2026 | Antigravity, OpenCode, Cline | Sem limites de tarefas; o dia a dia corre no GitHub Actions com Gemini.
2026-12-05 | Roteador de modelos com 3 fornecedores (Gemini, OpenRouter, NVIDIA) | Só Gemini | Se um falhar por limite ou retirada, os agentes continuam sem parar.

2026-12-09 | Ligar gerar-publicar, commits de memória/vídeos e deploy Pages no workflow diário; observar site/** no workflow de site | Continuar com workflow separado acionado por push, ou deploy manual | Um push com GITHUB_TOKEN não inicia site.yml; o diário precisa publicar os MP4 antes de validar/publicar pelo Buffer.

2026-12-09 | O fluxo Testar servicos deve testar os modelos de memoria/modelos.json e listar os canais Buffer sem publicar; falhas devolvem código não zero | Apenas registar o resultado no log com código zero | O dono precisa distinguir credencial válida de falha e confirmar canais antes do primeiro ciclo real.

2026-12-09 | O teste de serviços só falha IA se um fornecedor inteiro não tiver modelo OK, mas falha sempre se a consulta Buffer falhar | Falhar por qualquer modelo individual | Um timeout transitório de um modelo não deve anular um modelo funcional do mesmo fornecedor.

2026-12-09 | Dividir automaticamente falas longas em cartões visuais consecutivos, com tempos proporcionais dentro da batida | Reduzir texto aprovado ou falhar o render | Preserva o guião aprovado e mantém o vídeo em 30 segundos, sem cortar a fala.

2026-12-09 | Gerar quatro imagens com Pollinations sem chave; usar NVIDIA FLUX somente quando houver licenca de producao confirmada e fallback local se os servicos falharem | Usar NVIDIA API Trial em producao | Evitar custos e respeitar os termos do servico; animacoes e legendas ficam em ffmpeg, sem texto desenhado nas imagens base.
2026-12-09 | Antes de reutilizar um guiao diario, revalidar conformidade; regenerar se reprovado ou com --forcar | Reutilizar qualquer guiao existente do dia | Evitar publicar de novo um guiao de teste invalido; o fluxo novo passa por Roteirista, Humanizador e Conformidade.

2026-12-09 | Aceitar gui?es de 35-70 palavras e tentar ate tres rondas com feedback; ordenar os fornecedores OpenRouter, Gemini, NVIDIA e exigir no minimo 2048 tokens de saida | Manter 50-65 palavras ou tentar NVIDIA antes de Gemini | Acomodar gui?es bons mais curtos, evitar respostas vazias de modelos reasoning e reduzir esperas antes do Gemini.

2026-12-09 | Deduplicar publicacoes Buffer por canal e hash SHA-256 do texto enviado junto ao URL do video | Deduplicar pelo nome diario do ficheiro | Permite nova versao no mesmo dia e torna o replay exato idempotente, sem bloquear os restantes canais.

2026-12-09 | Manter PAUSA e PAUSA_PUBLICACAO ativos ate aprovacao humana da qualidade do video | Continuar ciclo/postagens enquanto se corrige qualidade | Bloqueia chamadas ao Buffer e permite que workflow agendado termine sem abrir Issue.

2026-12-09 | Usar quatro blocos longos com vídeo Pexels vertical, créditos na legenda e cartão final preto | Imagens geradas ou slides estáticos | Conteúdo real creditado, cortes temporizados pela fala e pausa de publicação mantida até aprovação do dono.

2026-12-10 | Tentar Gemini antes de OpenRouter e validar tool calls completas | OpenRouter primeiro, com chamadas truthy sem estrutura | Gemini reduz espera no fallback; respostas incompletas s?o descartadas e seguem para o pr?ximo modelo.

2026-12-10 | Exigir tool_choice=auto no modo Tools Gemini e normalizar tool calls/JSON antes da execu??o | Enviar tools sem escolha expl?cita e aceitar qualquer tool_calls truthy | Alinha o pedido com o exemplo oficial OpenAI-compatible Gemini e transforma respostas malformadas em falhas leg?veis que acionam fallback/ronda seguinte.

2026-12-10 | Gemini OpenAI compatibility: enviar tool_choice=auto e schemas sem additionalProperties | Encaminhar schemas completos sem adapta??o | Reduz incompatibilidades no formato das ferramentas e mant?m valida??o determin?stica no executor local.
2026-12-10 | Cascata de modelos com timeout de 45s: Gemini (2.5 Flash, 2.5 Flash-Lite, 3.5 Flash-Lite) com retries de 2s/4s em 429/503, OpenRouter free e NVIDIA rapida (Llama 3.3 70B, Nemotron Nano 8B) | Manter o Nemotron Ultra 550B ou Gemini 3.8 nao listado | O Ultra excedia o timeout e o 503 derrubava a cadeia; modelos rapidos encerram o ciclo sem custo.
2026-12-10 | Roteirista/Humanizador miram 115-145 palavras (limite de conformidade 95-165) e nao escrevem valores monetarios, percentagens nem medidas | Aceitar numeros genericos ou repetir o roteiro longo | Precos/medidas inventadas reprovavam sempre; contagens simples (T1, 2 tipos, 3 passos, minutos) sao normais e o validador bloqueia so dinheiro/percentual/medida.
2026-12-10 | Legendas .ass queimadas obrigatorias com ass= (branco, borda preta grossa, sombra, terco inferior) + .srt lateral; voz a +6% fixo; texto PT-BR conversado no Reels com veto a tom de blog; cenas filtradas por blacklist de ruido em todas as fontes (Coverr sem premium/IA, Openverse antes de Wikimedia, exif_transpose); cartao final "Veja o link na bio" de 2,5s com creditos dedupados so no cartao | Legendas opcionais com subtitles=, rate dinamico desde +0%, cartao de 4,5s em pt-PT e creditos duplicados na legenda | O video visto pelo dono nao tinha legendas, soava robotico e trazia cenas fora do assunto; filtro obrigatorio e blacklist eliminam essas falhas na origem.
