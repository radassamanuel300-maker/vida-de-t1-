# 13. Por verificar e próximas fases

## Pendências que exigem o dono
As ações estão agrupadas em, no máximo, três passos em `PENDENTE_HUMANO.md`.
Não se deve abrir nem clicar em links de afiliado; confirma-se a validade pela API ou painel.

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

## Estado das fases
| Fase | O que faz |
|---|---|
| 3 | Site e loja versão 2 existentes; domínio próprio por decidir |
| 4 | Skills, motor Tool Calling, permissões e ferramentas locais implementados; agentes ainda não têm todos um fluxo de trabalho autónomo próprio |
| 5 | Storyboard e cliente Buffer preparados com revalidação de conformidade, deduplicação e limites do X; falta renderizador de vídeo e associação de URL de MP4 |
| 6 | Workflow existente preservado; não foi ligado à publicação Buffer nesta alteração |

## Bloqueio de publicação
O storyboard não cria um MP4. A ferramenta Buffer recusa agendar sem um guião aprovado pela Conformidade, uma nova validação determinística e um URL HTTPS terminado em `.mp4`. A escolha de renderizador e alojamento gratuito continua por verificar; não se inventou uma integração nem se alterou o workflow.

## Risco: agendamento parado
O GitHub pode desligar fluxos agendados em repositórios públicos sem atividade durante muito tempo. Como a empresa grava memória todos os dias, deve manter-se ativa. **[VERIFICAR]**.
