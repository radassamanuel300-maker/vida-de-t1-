# 08. Segurança e regras

## As chaves
Guardam-se **só** como Secrets do GitHub (Settings, Secrets and variables, Actions). Nunca em ficheiros, código, logs, pedidos de alteração nem chats.

| Segredo | Para quê |
|---|---|
| `ALIEXPRESS_APP_KEY` | API da AliExpress |
| `ALIEXPRESS_APP_SECRET` | API da AliExpress |
| `ALIEXPRESS_TRACKING_ID` | Comissões creditadas a ti |
| `GEMINI_API_KEY` | Modelo de IA |
| `OPENROUTER_API_KEY` | Modelo de IA (reserva) |
| `NVIDIA_API_KEY` | Modelo de IA (reserva) |
| `BUFFER_API_KEY` | Publicar no Buffer |

Não se presume que algum Secret esteja configurado. O valor deve existir apenas nas definições privadas do GitHub Actions; não é lido, impresso ou guardado pelo código.

## Cuidado com ferramentas que mexem no repositório
O Copilot e outros assistentes podem alterar ficheiros sem ser pedido. Depois de cada sessão com um deles, vê o que mudou (GitHub Desktop, aba History ou Changes) e confirma que não há chaves nem alterações inesperadas.

## O repositório é público
Qualquer pessoa pode ler o código e a estratégia, mas não as chaves. Por isso nada de dados pessoais em ficheiros.

## Regras de ouro
1. Orçamento zero. Nunca gastar dinheiro nem inserir dados de pagamento.
2. Nunca inventar factos, preços, links, códigos ou resultados. Nunca prometer rendimentos.
3. Aviso de afiliado sempre visível. Conteúdo feito com IA identificado onde for exigido.
4. Links de afiliado só os gerados pela API ou pelo painel. Nunca os abrir nem clicar.
5. Sem falsa urgência ("só hoje" quando não é verdade), sem manipulação emocional, sem explorar vulnerabilidades do público (por exemplo solidão).
6. Sem spam, sem contas falsas.
7. Sem contornar CAPTCHAs, verificações de identidade nem bloqueios de plataformas.
8. Sem cosmética nem skincare.
9. Nada de promessas de saúde.

## Ferramentas por cargo
- O motor lê a Skill e filtra schemas com a matriz `agentes/comum/permissoes.py`; o executor aplica a mesma matriz.
- O Programador é o único cargo com AliExpress. O Gestor só acede ao Buffer; antes de publicar, exige aprovação separada do dono, revalidação da Conformidade e vídeo HTTPS.
- Os agentes não podem escrever em `memoria/aprovacoes_dono/`. O dono cria ali um registo explícito para cada publicação que autorizar.
- `memoria/PAUSA` bloqueia o motor e não pode ser alterado por ferramentas de agente.
- A Conformidade bloqueia moeda, percentagens, números sem fonte, alegações de experiência pessoal e falta dos avisos de afiliado/IA.

## Porque "contornar" não é permitido
A criatividade da empresa é sobre ferramentas, rotas e formatos. Nunca é esconder-se de proteções. Uma conta banida perde o público inteiro e todas as comissões. Se o obstáculo for uma regra, a solução é mudar o que a empresa faz (outro formato, outra rede, outro programa).

## Skills da comunidade (código de terceiros)
Uma skill executa instruções e scripts. Uma skill maliciosa podia roubar chaves. Por isso, antes de adicionar:
1. Usar só repositórios conhecidos, com muitas estrelas e mantidos.
2. Ler o `SKILL.md` e os scripts.
3. Fixar a versão (commit).
4. Chaves só nos Secrets, e só o passo que precisa as vê.
5. Registar em `memoria/DECISOES.md`.

## Cópia de segurança
De vez em vez, no repositório: Code, Download ZIP, e guardar no computador. Se o GitHub bloqueasse a conta, não se perdia tudo.
