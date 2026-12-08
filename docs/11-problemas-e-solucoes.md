# 11. Problemas e soluções

## Princípio
O objetivo nunca muda, o caminho muda. Uma API bloqueada ou uma ferramenta que desaparece é um problema de caminho, não de objetivo. A empresa nunca pára por causa de uma ferramenta.

## A escada de soluções (o Diretor de Soluções, por ordem)
1. Tentar novamente apenas dentro do limite finito específico da ferramenta.
2. Se persistir, registar a falha em `memoria/licoes.md` e parar esse passo.
3. O Diretor de Soluções pode escolher uma alternativa já registada, sem contornar bloqueios ou regras.
4. Pesquisar documentação atual antes de introduzir uma ferramenta nova.
5. Se o bloqueio continuar, preparar a tarefa técnica para o Engenheiro; não repetir indefinidamente.

Entretanto, o resto da empresa continua a trabalhar.

## Livro de alternativas
| Se falhar | Tentar por ordem |
|---|---|
| Modelo de IA | Fallback segundo `memoria/modelos.json` (atualmente OpenRouter, NVIDIA, Gemini). Registar erros sem credenciais |
| Buffer (limite ou TikTok não publica) | Meta Business Suite para Facebook e Instagram. Para o TikTok, pesquisar agendadores com integração oficial. Concentrar nas redes que funcionam |
| Voz (TTS) | Alternar vozes grátis. Se todas falharem, vídeo só com legendas e música |
| Imagens | Cenas SVG próprias (não dependem de ninguém) |
| Edição de vídeo | Alternar ferramentas de código aberto |
| GitHub Actions sem minutos | Reduzir a frequência, juntar tarefas, repositório público |
| Candidatura ao programa de afiliados | Registar o bloqueio e pedir decisão do dono; não trocar automaticamente para Temu |
| Alcance a cair | Mudar gancho, formato e hora, mais posts de valor sem link |
| Ferramenta desaparece | Pesquisar a substituta, testar e registar |

## Memória de lições
Cada problema fica em `memoria/licoes.md`: data, problema, o que se tentou, o que funcionou, o que evitar. Antes de tentar algo, a empresa consulta este ficheiro.

## Vigilância semanal
Uma vez por semana, o Diretor de Soluções pesquisa mudanças em limites, preços e regras e atualiza as alternativas **antes** de algo falhar.

## Erros reais que já aconteceram (5 de dezembro de 2026)
| Erro | O que significava | Como se resolveu |
|---|---|---|
| `InvalidAppKey` | A AliExpress recusava a chave | A app estava em modo Test. Pediu-se Apply Online e passou a Online. Reescreveram-se também os Secrets. Não se sabe ao certo qual das duas coisas resolveu |
| `ApiCallLimit` | Limite de frequência de pedidos | O script passou a esperar entre pedidos e a repetir até 4 vezes |
| `TrackingId input parameter error` (402) | Tracking ID recusado | Reescrever o Secret `ALIEXPRESS_TRACKING_ID` com o valor `default` |
| Erro 403 ao enviar alterações no VS Code | O terminal estava numa conta GitHub sem permissão de escrita | Trocar para a conta dona do repositório |
| Carregar pelo navegador não mantinha as pastas | O Upload files do site achata as pastas | Usar o GitHub Desktop |

**Lição:** resolver um erro de cada vez, lendo a mensagem completa, poupou tempo. Duas hipóteses estavam erradas (a quebra de linha nos Secrets e o `default` do Tracking ID), e os testes mostraram-no.

## Erros comuns do setup
- **O botão Run workflow não aparece:** ativa as Actions na aba Actions, e confirma que a pasta `.github/workflows` foi carregada.
- **"Faltam segredos":** falta criar algum Secret, com o nome exatamente igual (maiúsculas, sem espaços).
- **Erro 401 ou 403 da AliExpress:** chave ou segredo errados, ou a aplicação ainda não foi aprovada.
- **Erro 404 num modelo de IA:** o nome do modelo mudou; troca-o em `memoria/modelos.json`.
- **O Facebook não publica no Buffer:** aconteceu na automação anterior, e agora o Facebook está fora.
