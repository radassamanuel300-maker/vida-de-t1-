# 06. Redes sociais e site

## As redes
| Rede | Estado | Como publica |
|---|---|---|
| Instagram | Criada | Pelo Buffer (conta profissional) |
| TikTok | Criada | Pelo Buffer. **[VERIFICAR]** se publica direto ou só com lembrete no telemóvel |
| X | Escolhida para substituir o Reddit | Pelo Buffer, só posts originais |
| Facebook | Fora (o problema aconteceu na automação anterior) | n/a |
| Reddit | Fora | n/a |
| YouTube | Não usado | n/a |

## Buffer
A API pública documentada usa GraphQL no endpoint `https://api.buffer.com` e autenticação Bearer. O cliente do projeto lista canais e agenda posts originais; não implementa respostas, gostos ou mensagens automáticas. **[VERIFICAR com a conta]** os limites atuais do plano e os canais realmente ligados. O Instagram pode exigir uma Página do Facebook ligada: se pedir, cria uma só para essa ligação, sem publicar nela.

O Gestor agenda diretamente os guiões em `memoria/guioes/` cujo estado é aprovado pela Conformidade. Antes de enviar, o cliente volta a executar `tools/conformidade.py` e exige um URL HTTPS cujo caminho termina em `.mp4`. Também impede a repetição do mesmo guião no mesmo canal e limita links no X a, no máximo, um em cada três publicações.

## Vídeos
O Editor de Vídeo usa `edge-tts` com a voz `pt-PT-DuarteNeural`, Pillow e
`ffmpeg` instalado no sistema. Gera quatro cenas 1080×1920, um ficheiro SRT
e `site/videos/<id>.mp4`; só acrescenta `url_video` ao JSON aprovado, sem
alterar o guião. O URL usa `SITE_BASE_URL` ou, por omissão, o endereço GitHub
Pages do projeto. Antes de chamar o Buffer, a etapa `publicar` exige que o
MP4 responda HTTP 200.

O workflow atual do site não publica `site/videos/` e o workflow diário não
instala estas dependências nem chama `--etapa tudo`. Até existir um deploy
público dos vídeos e a integração do ciclo, o renderizador funciona localmente,
mas não agenda automaticamente publicações.

## Regras do X
- Agendar posts originais pelo Buffer é aceite.
- **Nunca:** respostas automáticas, menções, mensagens diretas, gostos ou reposts automáticos, seguir e deixar de seguir em massa.
- **Nunca** responder a posts de outras pessoas com links de afiliado (conta como spam).
- **Nunca** repetir o mesmo link muitas vezes. Variar texto e produtos.
- Ritmo baixo: 1 a 3 posts por dia. Só 1 em cada 3 leva link, com aviso de afiliado.
- Links não podem enganar (sem redirecionamentos escondidos).

## Bios (nome "Vida de T1")
**Curta (Instagram e TikTok):**
Morar sozinho em Portugal, em desenhos. Custos, truques e achados úteis para o teu T1. Links de afiliado no site.

**Média (campo "Sobre"):**
Vida de T1 mostra, em animação, como é morar sozinho em Portugal: quanto custa, como organizar uma casa pequena, como cozinhar para um e que coisas úteis valem a pena. Novo vídeo todos os dias. Todos os links estão no site. Os vídeos são feitos com ajuda de IA. Alguns links são de afiliado: se comprares por eles, podemos receber uma comissão, sem custo extra para ti.

**Longa (página Sobre do site):** ver o texto completo no organigrama e na conversa. Inclui a transparência sobre IA e afiliados e a frase de que não se inventam preços nem descontos.

As bios não têm emojis (só uma seta) e nenhuma frase de experiência pessoal, porque o canal é uma personagem.

## O site
Estático (HTML, CSS e JavaScript simples), alojado grátis no GitHub Pages. **[VERIFICAR]** as condições atuais; reserva: Cloudflare Pages.

| Página | Conteúdo |
|---|---|
| Início | O que é o canal, a personagem 2D, para quem é |
| `/links` | Botões para Instagram, TikTok e X, e para os produtos. É o link da bio |
| Produtos | Lista por categoria, lida de `site/produtos.json`. Sem preços fixos |
| Sobre | Como funciona o canal e como ganha dinheiro |
| Rodapé | Aviso de afiliado e política de privacidade (e cookies, se houver análise) |

A página `/links` é feita primeiro, antes do resto. O visual muda com a época através de `site/epoca.json`, sem refazer o site. **[VERIFICAR]** nas regras da AliExpress como podem ser mostrados os links de afiliado.

## Link na bio
Em todas as redes, o link é a página `/links` do site. **[VERIFICAR]** se o TikTok exige conta Business ou um número mínimo de seguidores para pôr link na bio. Até o site existir, usa-se temporariamente um serviço grátis de link na bio.
