# 07. Modelos de IA

## O que é
Os agentes pensam e escrevem através de modelos configurados em `memoria/modelos.json`. A ordem atual é:
1. **OpenRouter**
2. **NVIDIA**
3. **Gemini**

## Como funciona
Os agentes executam através de `agentes/comum/motor.py`. O motor carrega a Skill e oferece schemas de ferramentas segundo `agentes/comum/permissoes.py`. O cliente `agentes/comum/llm.py` mantém `completar` para texto e disponibiliza Tool Calling.
- Tenta os fornecedores pela ordem de `ordem` em `memoria/modelos.json` e os modelos de cada fornecedor pela ordem da lista. Se um falhar (limite diário, modelo retirado, erro do servidor), tenta o seguinte.
- Se a chave de um fornecedor for **inválida** (erro 401 ou 403), salta o fornecedor inteiro.
- Se todos falharem, levanta um erro com a lista do que aconteceu (sem mostrar chaves).
- Erros por fornecedor ficam no log sem valores de credenciais; falha de Tool Calling também tenta o fornecedor/modelo seguinte.
- O motor limita cada execução a oito interações e pára após três falhas de ferramenta.
- Devolve o texto e o nome do modelo que respondeu, para o Analista medir qual falha mais.

Os fornecedores recebem o formato de Chat Completions compatível com OpenAI. Nem todos os modelos podem aceitar ferramentas; esses erros acionam fallback.

## Permissões
Roteirista e Humanizador só recebem ferramentas de memória; Programador só recebe AliExpress; Gestor de Publicação só recebe Buffer; Conformidade só recebe a ferramenta de veto. O executor valida novamente a permissão, mesmo que o modelo tente inventar uma chamada.

## Configuração
`memoria/modelos.json` guarda a ordem e os nomes dos modelos. Os modelos grátis mudam e desaparecem, por isso **[VERIFICAR]** cada nome na documentação do fornecedor. Se aparecer "404" ou "modelo não encontrado", troca o nome nesse ficheiro. O Diretor de Soluções atualiza-o sozinho, e pode usar `descobrir_modelos()` para ver o que existe.

## Privacidade
Alguns fornecedores grátis usam os pedidos para melhorar os modelos. Por isso **nunca** se enviam chaves nem dados pessoais. Só guiões e textos públicos.

## Estado
Escrito e testado sem rede (limite no Gemini passa ao OpenRouter; chave inválida salta o fornecedor; falha total sem vazar chaves). Por confirmar: os nomes dos modelos e os limites grátis atuais de cada fornecedor.
