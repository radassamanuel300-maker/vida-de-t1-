# 05. API da AliExpress e conversão de links

## O que é
A AliExpress oferece uma API para afiliados. Com ela, os agentes geram links de afiliado e leem comissões sozinhos. O dono já tem a chave (App Key) e o segredo (App Secret).

## As três credenciais
| Nome no GitHub | O que é |
|---|---|
| `ALIEXPRESS_APP_KEY` | Identifica a tua aplicação |
| `ALIEXPRESS_APP_SECRET` | Segredo que assina os pedidos (nunca partilhar) |
| `ALIEXPRESS_TRACKING_ID` | Nome que faz as comissões serem creditadas a ti. O teu chama-se `default` |

O Tracking ID encontra-se no painel de afiliados (portals.aliexpress.com), em Settings, Tracking ID (ou Account, Tracking ID). Podem criar-se vários. Com vários, escolhe-se um para o script usar.

## Conversão de links, passo a passo
Ficheiro: `agentes/programador/converter_links.py`. Corre com o botão **Converter links AliExpress** na aba Actions.

1. **Entrada:** lê `site/produtos_entrada.txt`, um link normal por linha.
2. **Limpar:** o que identifica o produto é o número depois de `/item/`. O resto do link (pvid, scm, spm...) é rastreio e deita-se fora. O link limpo é `https://pt.aliexpress.com/item/<número>.html`.
3. **Armazém:** lê de onde o produto é enviado (por exemplo FR). Armazém na Europa chega mais depressa.
4. **Detalhes (primeiro):** chama `aliexpress.affiliate.productdetail.get` para título, imagem e comissão. Não guarda preços. Se falhar, o script continua.
5. **Gerar link de afiliado:** chama o método `aliexpress.affiliate.link.generate` com o Tracking ID. O resultado é um link curto como `s.click.aliexpress.com/e/...`. Gera o link mesmo que os detalhes tenham falhado.
6. **Encomendas:** chama `aliexpress.affiliate.order.list` para contar as encomendas dos últimos 30 dias.
7. **Saída:** escreve `site/produtos.json` (id, título, imagem, comissão, armazém, link de afiliado) e `memoria/teste_api.md` (o que correu bem e mal).

O passo 4 (detalhes) e o passo 6 (encomendas) são opcionais: se falharem, o script continua e regista um aviso.

**Melhorias feitas no repositório** (a versão do GitHub é a que manda): o fluxo limpa espaços e quebras de linha das três chaves antes de correr; o script mostra a resposta completa da AliExpress quando algo falha (com o segredo escondido); espera entre pedidos e repete até 4 vezes quando a AliExpress responde `ApiCallLimit`.

## Como o pedido é assinado (simples)
A AliExpress exige que cada pedido leve uma assinatura. O script ordena os dados, junta-os, e calcula uma assinatura com o App Secret (HMAC-SHA256). O segredo nunca viaja no pedido, só a assinatura.

## Regras
- **Os agentes nunca abrem nem clicam** nos links de afiliado. O script valida só pela resposta da API. O dono pode abrir o link **uma vez**, só para ver que leva ao produto certo, e **nunca deve comprar por um link seu**. **[VERIFICAR]** as regras do programa sobre cliques e compras nos próprios links.
- Só usar links gerados pela API ou pelo painel. Nunca mexer na estrutura do link.
- **Sem preços fixos** no site. Se se mostrar preço, tem de ser atualizado todos os dias e indicar a data.
- O script nunca escreve chaves em ficheiros nem em logs (tudo passa por uma função que as esconde).

## Estado
**Funciona de ponta a ponta no GitHub Actions** (teste de 5 de dezembro de 2026): 1 de 1 detalhes lidos e 1 de 1 links gerados. O `site/produtos.json` ficou com o título (caixa de lixo inteligente automática), a imagem, a comissão (7,0%) e o link de afiliado. A **descrição ficou vazia** (`null`) porque a AliExpress não a enviou, e nada foi inventado. Mais tarde, o agente de texto escreve a descrição.

Se algo falhar, o erro exato fica em `memoria/teste_api.md`.

## A aplicação tem de estar Online
No painel de programadores da AliExpress, a aplicação começa em modo **Test**. Em modo Test, a API responde `InvalidAppKey`. É preciso pedir **Apply Online** e esperar que passe a Online.

## Callback URL
A Callback URL da app na AliExpress ainda aponta para outro projeto (`universidadepessoal-cibernetica`). Não impediu nada até agora, mas convém trocá-la quando o site existir.

## Outros métodos úteis (para fases futuras)
`hotproduct.query` (produtos em destaque), `product.query` (procura por palavra-chave), `featuredpromo.get` (campanhas), `order.get` (detalhe de encomendas).
