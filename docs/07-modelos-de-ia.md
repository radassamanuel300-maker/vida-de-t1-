# 07. Modelos de IA

## O que é
Os agentes pensam e escrevem através de modelos de IA grátis. Há três fornecedores, tentados por esta ordem:
1. **Gemini** (chave `GEMINI_API_KEY`)
2. **OpenRouter** (chave `OPENROUTER_API_KEY`)
3. **NVIDIA** (chave `NVIDIA_API_KEY`)

## Como funciona
Todos os agentes chamam um só ponto: `agentes/comum/llm.py`, função `completar`.
- Tenta o primeiro modelo do Gemini. Se falhar (limite diário, modelo retirado, erro do servidor), tenta o seguinte.
- Se a chave de um fornecedor for **inválida** (erro 401 ou 403), salta o fornecedor inteiro.
- Se todos falharem, levanta um erro com a lista do que aconteceu (sem mostrar chaves).
- Devolve o texto e o nome do modelo que respondeu, para o Analista medir qual falha mais.

Os três falam o mesmo formato (compatível com OpenAI), por isso um só código serve.

## Configuração
`memoria/modelos.json` guarda a ordem e os nomes dos modelos. Os modelos grátis mudam e desaparecem, por isso **[VERIFICAR]** cada nome na documentação do fornecedor. Se aparecer "404" ou "modelo não encontrado", troca o nome nesse ficheiro. O Diretor de Soluções atualiza-o sozinho, e pode usar `descobrir_modelos()` para ver o que existe.

## Privacidade
Alguns fornecedores grátis usam os pedidos para melhorar os modelos. Por isso **nunca** se enviam chaves nem dados pessoais. Só guiões e textos públicos.

## Estado
Escrito e testado sem rede (limite no Gemini passa ao OpenRouter; chave inválida salta o fornecedor; falha total sem vazar chaves). Por confirmar: os nomes dos modelos e os limites grátis atuais de cada fornecedor.
