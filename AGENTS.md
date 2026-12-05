# AGENTS.md: Vida de T1

Empresa autónoma que gera dinheiro com um canal de animação 2D flat chamado
"Vida de T1" (morar sozinho em Portugal, português de Portugal).
O plano completo está em `organigrama-e-ceo.md`, que manda sobre este ficheiro.

## Missão
Gerar comissões de afiliado (AliExpress pela API; Temu como reserva) com
vídeos curtos publicados pelo Buffer em Instagram, TikTok e X.
Meta inicial: 10 € de comissão confirmada, depois 20, 30, 50, 100.
Facebook e Reddit estão fora.

## Cargos e pastas
Cada cargo tem código em `agentes/<cargo>/` e skills em `skills/<cargo>/`
(mapa completo na secção 14 do organigrama).

## Segredos (só como Secrets do GitHub)
ALIEXPRESS_APP_KEY, ALIEXPRESS_APP_SECRET, ALIEXPRESS_TRACKING_ID,
GEMINI_API_KEY, OPENROUTER_API_KEY, NVIDIA_API_KEY, BUFFER_API_KEY.
Nunca em ficheiros, código, logs ou pedidos de alteração.

## Modelos de IA
Todos os agentes chamam `agentes/comum/llm.py` (função `completar`).
Ordem: Gemini, depois OpenRouter, depois NVIDIA, definida em
`memoria/modelos.json`. Se um falhar, passa ao seguinte. O Diretor de
Soluções atualiza os nomes dos modelos quando algum desaparecer.
Nunca enviar chaves nem dados pessoais nos pedidos (os modelos grátis
podem guardar os prompts): só guiões e textos públicos.

## Regras
- Só ferramentas grátis e sem cartão. Nunca gastar dinheiro.
- Nunca inventar dados, preços, links, códigos de desconto ou "eu testei".
- Links de afiliado só os gerados pela API ou pelo painel. Nunca os abrir
  nem clicar neles. Aviso de afiliado sempre visível.
- Sem falsa urgência, sem manipulação, sem spam, sem contas falsas, sem
  contornar CAPTCHAs, verificações ou bloqueios.
- Se uma abordagem falhar 3 vezes, mudar de abordagem (secção 7).
- O que só o dono pode fazer vai para `PENDENTE_HUMANO.md` (máximo 3 passos).
- Tudo marcado [VERIFICAR] confirma-se na documentação atual antes de usar.

## Memória
`memoria/ESTADO.md`, `memoria/receita.json`, `memoria/licoes.md`,
`memoria/DECISOES.md`. Ler no início, atualizar no fim.
