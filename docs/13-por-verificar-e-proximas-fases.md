# 13. Por verificar e próximas fases

## Tarefas pendentes do dono (5 de dezembro de 2026)
1. No GitHub Desktop, **Fetch origin** e **Pull origin**.
2. Abrir o link de afiliado **uma vez** no navegador, para confirmar que leva ao produto certo (sem comprar).
3. Enviar a pasta `docs` para o GitHub (ficheiro 10, Parte 1).
4. **Rever o que o Copilot alterou** em `organigrama-e-ceo.md` e na pasta `memoria`, porque não foi pedido e não foi revisto. No GitHub Desktop, a aba History mostra o que mudou em cada commit.
5. Trocar a Callback URL da app na AliExpress quando o site existir.
6. Descrição do produto: pedir ao agente de texto, mais tarde.

## Por verificar (confirmar na fonte oficial antes de contar com isto)
**AliExpress**
- Nomes e parâmetros exatos dos métodos da API.
- Taxas de comissão por categoria e teto por pedido.
- Duração do rastreio do clique (as fontes não concordam).
- Mínimo de levantamento e taxas (um valor de cerca de 16 $ de mínimo e cerca de 15 $ de taxa foram reportados).
- Se há PayPal.
- Regras de cupões, pesquisa paga e tráfego incentivado.
- Como os links de afiliado podem ser mostrados no site.
- Prazos de entrega para Portugal e se o preço mostrado já inclui os direitos de importação da UE.
- O que a candidatura pede (perfil de publisher, dados fiscais).

**Redes e Buffer**
- Se o plano grátis do Buffer deixa ligar o X como terceiro canal.
- O que é o `default` do Tracking ID e se convém criar um por rede (instagram, tiktok, x).
- Se o TikTok publica direto ou só com lembrete.
- Se o X exige a etiqueta "Automated" em posts agendados.
- Se o TikTok exige conta Business ou seguidores para link na bio.
- Se o Instagram no Buffer exige uma Página do Facebook.

**Modelos de IA**
- Nomes atuais dos modelos grátis e limites diários de Gemini, OpenRouter e NVIDIA.

**Site**
- Condições atuais do GitHub Pages (reserva: Cloudflare Pages).
- Skills da comunidade ainda **não auditadas** (ler scripts, fixar commit).
- Licença do Remotion para uso comercial (reserva: HandDraw ou motion-video-skill).

**Programa Temu (reserva)**
- Se o canal de vídeo se enquadra no programa de afiliados ou no de influencers.

## Próximas fases
| Fase | O que faz |
|---|---|
| 3 | **Próximo passo.** O Programador cria o site estático, com a página `/links` primeiro, e publica-o no GitHub Pages |
| 4 | O CEO e os restantes agentes, uma skill por cargo. Skills da comunidade só depois da auditoria |
| 5 | Produção de vídeo 2D flat (SVG, voz grátis, legendas, ffmpeg) e publicação pelo Buffer em Instagram, TikTok e X |
| 6 | Ciclos diário e semanal no GitHub Actions, com memória, relatório semanal e o protocolo autodidata |

## Ponto por decidir na Fase 5: os vídeos
O GitHub tem limites de tamanho e não é bom armazém de vídeo. O plano é gerar os vídeos no Actions, entregá-los ao Buffer e apagá-los do repositório depois de publicados, guardando só os últimos dias.

## Risco: agendamento parado
O GitHub pode desligar fluxos agendados em repositórios públicos sem atividade durante muito tempo. Como a empresa grava memória todos os dias, deve manter-se ativa. **[VERIFICAR]**.
