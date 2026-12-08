# Arquivo: 10. Setup passo a passo (para o dono)

Este guia é um registo histórico do setup inicial. Os passos e o estado de
contas/Secrets podem ter mudado; não o uses para inferir se algum Secret está
atualmente configurado.

Faz **um passo de cada vez**. Se te perderes, diz só o número do passo e manda uma captura de ecrã.

## Parte 1: Pôr os ficheiros no GitHub (pelo GitHub Desktop)
O carregamento pelo navegador não mantém as pastas, por isso usa-se o **GitHub Desktop**.
1. Abre o GitHub Desktop e escolhe o repositório `vida-de-t1-`.
2. Clica em **Fetch origin** e depois em **Pull origin**, para o teu computador ficar igual ao GitHub.
3. Extrai o zip (botão direito, Extrair tudo) para a **pasta do repositório** no teu computador, de modo a ficar lá uma pasta `docs`. Aceita substituir ficheiros se perguntar.
4. Volta ao GitHub Desktop. Aparecem os ficheiros alterados.
5. Escreve uma mensagem curta (por exemplo `docs`) e clica em **Commit to main**.
6. Clica em **Push origin**.
7. No github.com, confirma que vês as pastas `agentes`, `docs`, `memoria` e `site`.

## Parte 2: Guardar as chaves (já feito)
Estão guardadas as chaves da AliExpress, do Buffer, do Gemini, da NVIDIA e do OpenRouter. Se precisares de alterar alguma, para cada uma: Settings, Secrets and variables, Actions, New repository secret, nome, valor, Add secret.
- `ALIEXPRESS_TRACKING_ID` com o valor `default`, **sem espaços nem quebra de linha**.
- Se uma chave der erro estranho, apaga o Secret e escreve-o outra vez. Ao colar, confirma que não ficou nenhum espaço ou linha a mais.

## Parte 3: O teste (já feito com sucesso uma vez)
10. Aba Actions (ativa se pedir).
11. Clica em Converter links AliExpress.
12. Run workflow, depois o botão verde Run workflow.
13. Espera 1 a 2 minutos e atualiza.
14. Aba Code, pasta `memoria`, abre `teste_api.md` e copia o texto.
15. Cola o texto no chat (sem chaves).

## Parte 4: Quando tiveres energia
16. No Buffer, liga o Instagram (conta profissional), o TikTok e o X.
17. Em cada rede, cola a descrição curta.
18. O link da bio fica para quando o site existir.

## Mais tarde
Quando o site existir (Fase 3): Settings, Pages, Source, GitHub Actions.
