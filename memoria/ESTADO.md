# Estado (atualizado após implementação da Fase 5)

- Fase 1 (estrutura): feita e no GitHub.
- Fase 2 (conversão de links da AliExpress): funciona de ponta a ponta. Lê título, imagem e comissão, e gera o link de afiliado. A descrição não vem na API e fica `null`. O formato de `site/produtos_entrada.txt` é `link | categoria | quente`.
- Fase 3 (site): feita. Loja versão 2 no GitHub Pages, em amarelo e branco, com a mascote Mikey, categorias e etiqueta Quente. Endereço: https://radassamanuel300-maker.github.io/vida-de-t1-/ (domínio próprio por decidir).
- Roteador de modelos (`agentes/comum/llm.py`): escrito e testado sem rede. Cascata por timeout de 45s: Gemini (gemini-2.5-flash, gemini-2.5-flash-lite, gemini-3.5-flash-lite; retries 2s/4s em HTTP 429/503), OpenRouter free e NVIDIA rapida (meta/llama-3.3-70b-instruct, nvidia/llama-3.1-nemotron-nano-8b-v1).
- Teste dos serviços (`scripts/testar_servicos.py`): lê `memoria/modelos.json`, consulta modelos configurados e lista canais Buffer em modo de leitura; workflow passa BUFFER_API_KEY e falha se algum teste falhar. A execução real para validar a nova GEMINI_API_KEY continua pendente.
- Buffer: chave guardada, por testar. Instagram, TikTok e X por confirmar ligados.
- Fase 4 (motor, permissões e fluxo de texto): implementada; os cargos de vídeo e publicação usam adaptadores do motor.
- Fase 5 (vídeo): renderizador 9:16 com Edge TTS, Pillow e ffmpeg; grava MP4/SRT em `site/videos/` e associa `url_video` ao guião sem alterar o texto aprovado.
- CEO: suporta `--etapa gerar|publicar|tudo`; a publicação exige HTTP 200 antes do Buffer.
- Workflows ligados para o ciclo automático: o diário instala ffmpeg e requirements, executa gerar, guarda memória e vídeos, publica site/ no Pages com até 3 tentativas de 15 s, executa publicar e guarda novamente memória. O workflow do site observa site/** e tem o mesmo retry do deploy.
- Fase 6 (ciclo automático completo): workflows atualizados e validados; falta confirmar execução real com os Secrets e o alojamento Pages.
- 2026-12-09: auditoria pré-voo adicionou teste E2E offline do diário; python -m unittest discover -s tests -v e python -m compileall -q agentes tools scripts tests passaram (31 testes).
- 2026-12-09: corrigido o sys.path para execução direta de testar_servicos.py e ceo.py; listar_modelos.py e converter_links.py já tinham a correção. Testes: 34 passaram e compileall passou.

- Render de vídeo: cartões de fala longos agora reduzem fonte até 28 px e dividem-se em frames temporais; --etapa gerar pode reutilizar decisão/guiao do mesmo dia. 36 testes e compileall passaram.

- 2026-12-09: render atualizado para quatro imagens Pollinations sem chave, reserva NVIDIA NIM condicionada a licenca de producao e fallback local; Edge TTS WordBoundary cria legendas de ate cinco palavras, ffmpeg aplica zoompan/xfade a 24 fps. Conformidade limita guioes a 50-68 palavras e veta medidas inventadas por extenso. 41 testes offline e compileall passaram. O ambiente local nao tem ffmpeg no PATH; render real continua pendente.
- 2026-12-09: removidos o guiao, MP4 e SRT de teste do dia. O ciclo agora revalida guioes aprovados, regenera os reprovados e respeita --forcar; Roteirista e Humanizador produzem quatro frases com 35-70 palavras e sem numeros/medidas por extenso. 44 testes e compileall passaram.

- 2026-12-09: gui?es agora aceitam 35-70 palavras; o ciclo tenta ate tres rondas e passa motivos entre tentativas. O router for?a max_tokens minimo 2048 e usa ordem OpenRouter, Gemini, NVIDIA. O passo do workflow verifica ffmpeg antes de instalar.

- 2026-12-09: Buffer deduplica por canal e SHA-256 do texto efetivamente enviado mais URL do MP4; replay identico retorna resultado idempotente. CEO avisa e continua pelos outros canais. Testes offline cobrem video novo no mesmo dia e replay identico.

- 2026-12-09: Postagens pausadas pelo dono com memoria/PAUSA e memoria/PAUSA_PUBLICACAO. CEO gerar/publicar e tools/buffer.py terminam sem erro fatal nem chamadas ao Buffer quando pausados.

- 2026-12-09: novo formato de 120-160 palavras em quatro blocos; Pexels video search vertical com crédito na legenda, reserva /v1/search e fundo escuro; render sincronizado a WordBoundary, 24 fps e ecrã preto final. PAUSA e PAUSA_PUBLICACAO mantidas.

- 2026-12-10: convertidos os bytes CP1252 inv?lidos para UTF-8 em tr?s ficheiros de mem?ria; teste novo verifica todos os .md/.json/.py/.txt. Gemini passou para primeiro fornecedor; llm valida tool calls e reporta respostas sem conte?do. 62 testes e compileall passaram. PAUSA_PUBLICACAO continua ativa.
- 2026-12-10: corrigidos os 3 erros do diario (Gemini 503 sem cascata util, NVIDIA lenta e de timeout, roteiros longos com precos/medidas inventadas). Cascata Gemini 2.5 Flash -> Flash-Lite -> 3.5 Flash-Lite com retries e timeout de 45s, NVIDIA rapida sem o 550B, Roteirista/Humanizador mire 115-145 palavras (limite 95-165) e proibicao de valores monetarios/percentagens/medidas, validador que bloqueia so esses valores. 87 testes e compileall passaram ate esta correcao. PAUSA_PUBLICACAO continua ativa.

- 2026-12-10: diagn?stico de ronda agora imprime etapa, tipo e erro real resumido com Secrets redigidos. JSON tolera prosa e fences Markdown; Gemini recebe tool_choice=auto e as tool calls/argumentos s?o normalizados antes do motor. Teste E2E offline cobre gerar aprovado com quatro blocos, tool call e respostas Markdown.

- Gemini tool calling agora recebe tool_choice=auto e schemas simplificados; motor aceita argumentos JSON cercados e o ciclo exp?e erro real por etapa com Secrets redigidos.
- 2026-12-10: video corrigido nos 5 pontos do dono — legendas .ass queimadas obrigatorias (ass=, branco/borda grossa/sombra, terco inferior) com .srt lateral; voz edge-tts rate=+6% fixo; Roteirista/Humanizador vetam tom de blog e escrevem como conversa PT-BR no Reels; cascata de cenas com blacklist de ruido (fone/black friday/liquidificador/roteador/barril/screenshot...) em todas as fontes, Coverr is_premium:false,is_ai_generated:false, Openverse antes de Wikimedia e ImageOps.exif_transpose() nas fotos; cartao final "Veja o link na bio" de 2,5s com creditos dedupados so no cartao. Artefactos de 2026-12-10 apagados, PAUSA_PUBLICACAO mantida. 96 testes, compileall e git diff --check passaram.
