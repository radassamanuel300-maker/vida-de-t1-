# ORGANIGRAMA DA EMPRESA IA E CARTA DO CEO

Projeto: canal de vídeos 2D flat sobre "morar sozinho em Portugal" (Instagram, TikTok e X via Buffer; Facebook e Reddit fora por agora), com links de afiliado (AliExpress como principal e Temu como reserva, ver secção 11) em 1 a 2 dos 5 posts diários.
Princípio: o dono faz o setup uma vez. Depois disso, a empresa corre sozinha. O CEO decide.

---

## 1. Organigrama

```
                      DONO (só setup e contas)
                              |
                            CEO
   ___________________________|______________________________
   |            |            |             |                 |
 Diretor de  Diretor de   Gestor de     Analista e       Programador
 Conteúdo    Produção     Publicação    Conformidade     (site e links)
   |            |
 Roteirista  Diretor de Arte
 Humanizador Editor de Vídeo

 Engenheiro (Jules): corrige e melhora o código quando o CEO pede
 Diretor de Soluções: quando algo falha, encontra outro caminho
 Diretor de Receita: metas de dinheiro, funil e lucro
 Radar de Tendências e Épocas: calendário sazonal e tendências
```

Cada "agente" é uma função no repositório: uma skill (`skills/<nome>/SKILL.md`) mais um script Python que chama o modelo de IA gratuito com essa função. O CEO é o script que corre primeiro e atribui o trabalho aos outros.

## 2. Cargos

| Cargo | Missão | Lê | Escreve |
|---|---|---|---|
| **CEO** | Decide a estratégia, atribui tarefas, corta o que não rende, aprova mudanças | Métricas, memória, relatórios dos diretores | `estrategia.json`, `DECISOES.md`, tarefas da semana |
| **Diretor de Conteúdo** | Organiza o calendário e os pilares (custos, casa pequena, cozinhar para um, dicas, achados); define que formato e que produto entram em cada dia; escolhe horas de publicação | `estrategia.json`, histórico, tendências | `calendario.json` |
| **Roteirista** | Escreve guiões de 20 a 30 segundos, em português de Portugal, com gancho nos primeiros 2 segundos e variação entre dias | `calendario.json`, skill de guião | `conteudo/fila_videos.json` |
| **Diretor de Arte** | Garante o estilo flat 2D: paleta fixa, formas simples, personagem sempre igual; cria as cenas em SVG a partir de peças fixas | Guiões, skill de estilo | Cenas SVG |
| **Editor de Vídeo** | Junta cenas, voz, legendas e música; exporta 9:16 | Cenas, guiões | `conteudo/prontos/*.mp4` |
| **Gestor de Publicação** | Repõe a fila do Buffer (Facebook, Instagram, TikTok), respeita limites, repete tentativas falhadas | Vídeos prontos, calendário | Fila no Buffer, `publicados.json` |
| **Analista** | Lê métricas e cliques, compara formatos, escreve o relatório semanal | Métricas das redes e do Buffer | `memoria/relatorio.md` |
| **Conformidade** | Revê cada vídeo antes de entrar na fila: aviso de afiliado, sem preços ou descontos inventados, sem "eu testei" falso, regras de conteúdo sintético | Guiões e legendas | Aprova ou devolve com a razão |
| **Humanizador** | Revê tudo o que é texto (guiões, legendas, textos do site) para soar natural e com a voz do canal, sem mudar os factos | Texto do Roteirista, skill de voz, amostra de voz do canal | Texto final humanizado, com registo do que mudou |
| **Programador** | Constrói e mantém o site: lista de produtos, página de links para as redes, explicação do canal; publica-o grátis | `LINKS_AFILIADOS.md`, `produtos.json`, estratégia do CEO | `site/`, publicação automática do site |
| **Diretor de Receita** | Garante que a empresa gera dinheiro: define a meta em vigor, mede o funil (cliques, pedidos, comissão), calcula quanto falta e propõe ajustes ao CEO | Métricas, painel da Temu, `memoria/` | `memoria/receita.json`, relatório de metas, propostas ao CEO |
| **Radar de Tendências e Épocas** | Segue a internet e o calendário (Natal, Ano Novo, Dia dos Namorados, Black Friday...); prepara o conteúdo e o tema do site para cada época | Pesquisa na web, Google Trends, calendário | `memoria/epocas.json`, `site/epoca.json`, sugestões ao Diretor de Conteúdo |
| **Engenheiro (Jules)** | Corrige erros do código e dos fluxos, melhora scripts a pedido do CEO | Tarefas técnicas abertas pelo CEO | Pedidos de alteração (PR) |
| **Diretor de Soluções** | Quando algo falha ou é bloqueado, encontra outra maneira de atingir o mesmo objetivo; pesquisa ferramentas e rotas novas; guarda o que aprendeu | Erros, `memoria/licoes.md`, pesquisa na web | `memoria/licoes.md`, tarefas ao Engenheiro, relatório de alternativas ao CEO |

## 3. Carta do CEO

### Autoridade (decide sozinho, sem pedir)
- Formatos, temas, ganchos, horas de publicação e ritmo (de 3 a 5 posts por dia).
- Proporção de posts com link de afiliado, entre 20% e 40%.
- Pausar ou cortar formatos, produtos e pilares com mau desempenho.
- Substituir uma ferramenta por uma reserva grátis quando um limite falha.
- Abrir tarefas ao Engenheiro quando algo não funciona.
- Adicionar skills da comunidade, só da lista aprovada (secção 5).

### Limites (nunca faz)
- Gastar dinheiro ou inserir dados de pagamento.
- Aceder a contas pessoais do dono ou guardar chaves em ficheiros.
- Inventar preços, descontos, links, resultados ou "eu testei".
- Prometer rendimentos.
- Mudar o nicho inteiro antes de ter 60 dias de dados. Depois disso pode propor e executar a mudança, registando a razão.

### Ciclo do CEO
**Todos os dias (antes de produzir):**
1. Lê `memoria/` e os resultados de ontem.
2. Confirma que a fila do Buffer tem pelo menos 2 dias de posts.
3. Atribui as tarefas do dia ao Diretor de Conteúdo.

**Todas as semanas (domingo):**
1. Lê o relatório do Analista.
2. Aplica as regras de decisão (abaixo).
3. Atualiza `estrategia.json` e escreve em `DECISOES.md`: data | decisão | alternativas | motivo.

### Regras de decisão
- Métrica principal: **cliques no link**. Depois, pedidos e comissões. Visualizações só servem para perceber alcance.
- Um formato precisa de **10 publicações** antes de ser avaliado.
- Os 25% melhores formatos recebem mais publicações. Os 25% piores são cortados.
- Uma experiência nova por semana (formato, gancho ou hora), com duração mínima de 14 dias.
- Se um vídeo for muito parecido com os dos últimos 7 dias, o Diretor de Conteúdo tem de variar guião, imagem e ritmo.

### Quando algo falha
Aplica-se o protocolo autodidata da secção 7: a empresa tenta várias soluções antes de considerar um problema bloqueado. Só se o bloqueio durar mais de 48 horas, depois de esgotada a escada de soluções, o CEO abre uma Issue no repositório (o GitHub envia e-mail ao dono). **Esta é a única forma de o dono ser incomodado.**

## 4. Setup único do dono (e mais nada)

1. Criar o repositório no GitHub.
2. Ligar o Jules ao repositório e colar o prompt de construção.
3. Criar as contas de Facebook (Página), Instagram (profissional) e TikTok.
4. Ligar as 3 ao Buffer.
5. Guardar nos Secrets do repositório: chave do Gemini (Google AI Studio) e chave do Buffer.
6. Candidatar-se ao programa da Temu e passar a verificação de tráfego.
   **[VERIFICAR]** se o teu canal de vídeo se enquadra no programa de afiliados ou no programa de influencers, e guardar o link real em `LINKS_AFILIADOS.md`.

## 5. Skills da comunidade (regra de segurança)

O CEO só adiciona skills que cumpram **todas** estas condições:
1. Repositório conhecido, com muitas estrelas e mantido.
2. Lido o `SKILL.md` e os scripts, sem acesso a rede ou a chaves sem necessidade.
3. Versão fixada (commit).
4. Registada em `DECISOES.md`.

## 6. Prompt para o Jules (implementar este organigrama)

```
Implementa neste repositório a empresa descrita em organigrama-e-ceo.md.
Cria: AGENTS.md (missão e regras), uma skill por cargo em skills/, um script
Python por cargo em agentes/, o CEO em agentes/ceo.py, memoria/ com
estrategia.json, DECISOES.md e relatorio.md, e dois fluxos do GitHub
Actions: diario.yml (CEO, depois produção e publicação) e semanal.yml
(CEO e Analista). Usa só ferramentas grátis sem cartão e chaves só como
Secrets. Implementa também o Diretor de Soluções e o protocolo autodidata da secção 7,
o Humanizador e o Programador da secção 9, e o Diretor de Receita e o Radar da secção 10, e a integração com a API da AliExpress da secção 12
(escada de soluções e memoria/licoes.md). Começa pelo AGENTS.md e pelo
esqueleto, depois um cargo de cada vez, testando cada um antes de passar
ao seguinte.
```

---

## 7. Autodidata: como a empresa resolve bloqueios

**Princípio:** o objetivo nunca muda, o caminho muda sempre que for preciso. Uma API bloqueada, um limite esgotado ou uma ferramenta que desaparece são problemas de caminho, não de objetivo. A empresa nunca pára por causa de uma ferramenta.

### 7.1 Escada de soluções (o Diretor de Soluções percorre por ordem)

1. **Repetir** com espera (o erro pode ser temporário).
2. **Reserva:** usar a ferramenta alternativa já registada (secção 7.2).
3. **Pesquisar:** procurar na web ferramentas grátis novas para a mesma função, ler a documentação atual e testar numa tarefa pequena.
4. **Outra rota para o mesmo resultado:** por exemplo, em vez de publicar por API, usar o agendador oficial da própria rede; em vez de uma voz externa, usar uma voz local.
5. **Redesenhar o passo:** simplificar ou mudar o formato para que o passo deixe de depender daquilo que falha.
6. **Pedir ao Engenheiro (Jules)** para construir uma solução própria no repositório.
7. **Só depois**, se o bloqueio passar de 48 horas, abrir uma Issue ao dono.

Entretanto, o resto da empresa continua a trabalhar nas partes que funcionam.

### 7.2 Livro de alternativas (ponto de partida; o Diretor de Soluções expande-o)

| Se falhar | Alternativas a tentar, por ordem |
|---|---|
| Modelo de IA grátis (quota ou modelo retirado) | Outro modelo do mesmo fornecedor, depois outro fornecedor grátis (Gemini, Groq, OpenRouter, NVIDIA). Espalhar os pedidos ao longo do dia. Guardar respostas repetíveis em cache. |
| Buffer (limite ou TikTok não publica) | Meta Business Suite para Facebook e Instagram. Para o TikTok, pesquisar outros agendadores com integração oficial do TikTok e testar o plano grátis. Concentrar a produção nas redes que funcionam. |
| Voz (TTS) | Alternar entre as vozes grátis pesquisadas (principal e reservas). Se todas falharem, vídeo só com legendas e música. |
| Imagens e vídeos de stock | Cenas em SVG próprias (não dependem de ninguém). |
| Edição e renderização | Alternar entre ferramentas de código aberto (por exemplo ffmpeg ou bibliotecas Python de vídeo). |
| GitHub Actions sem minutos | Reduzir a frequência, juntar tarefas num só fluxo, ou passar o repositório a público (os Secrets continuam privados). |
| Candidatura Temu recusada ou sem verificação | Candidatar-se ao outro programa da Temu (afiliados ou influencers), pesquisar outras redes de afiliados e testar produtos de lojas que aceitem o canal. |
| Alcance a cair | Mudar gancho, formato e hora; aumentar posts de valor sem link; testar um pilar de conteúdo novo. |
| Ferramenta que desaparece | Pesquisar a substituta, testar e registar. |

### 7.3 Memória de lições

Cada problema resolvido (ou não) é registado em `memoria/licoes.md`:
`data | problema | o que se tentou | o que funcionou | o que evitar`.
Antes de tentar uma solução, a empresa consulta este ficheiro. Assim os problemas repetem-se menos e a empresa fica mais inteligente com o tempo.

### 7.4 Vigilância semanal

Uma vez por semana, o Diretor de Soluções pesquisa mudanças em limites, preços e regras das ferramentas e das redes usadas e atualiza o livro de alternativas **antes** de algo falhar.

### 7.5 O que "arranjar outra maneira" NÃO significa

A criatividade é sobre ferramentas, rotas e formatos. Nunca é contornar regras ou proteções. A empresa **não**:

- resolve CAPTCHAs nem verificações de identidade por meios automáticos;
- cria contas falsas ou extra para fugir a limites ou a bloqueios;
- tenta recuperar uma conta banida por outra via escondida, nem esconde a origem automática dos posts quando a plataforma exige que seja assinalada;
- usa métodos que violem os termos das plataformas ou das ferramentas.

Isto protege o negócio: uma conta banida perde todo o público e todas as comissões. Se o obstáculo for uma regra e não uma falha técnica, a solução é mudar o que a empresa faz (outro formato, outra rede, outro programa), não esconder o problema. Se não houver caminho legítimo, regista a lição e passa à escada seguinte.

---

## 8. Lista inicial de skills da comunidade (a rever antes de fixar versão)

Encontradas em dezembro de 2026. **Ainda não foram auditadas.** Antes de adicionar cada uma, aplicar a secção 5 (ler o `SKILL.md` e os scripts, fixar o commit, registar em `DECISOES.md`). Quase todas estão em inglês; a nossa skill `roteiro-pt-pt` corre por cima para garantir português de Portugal.

| Cargo | Repositório | O que traz |
|---|---|---|
| Editor de Vídeo | `remotion-dev/skills` (oficial do Remotion) | Como criar vídeos em código com React: animações, áudio, legendas, transições |
| Editor de Vídeo | `ToBeWin/HandDraw-Skill` | Animação a partir de SVG com Remotion, FFmpeg e voz grátis Edge TTS, sem chave de API nem conta |
| Editor de Vídeo (reserva) | `farhan-syah/motion-video-skill` | Cenas em HTML, CSS e SVG renderizadas com Chromium e ffmpeg |
| Diretor de Arte | `liuyunlong2021-wq/SVG-skills` | Animação SVG com CSS puro, no estilo flat geométrico, sem dependências |
| Diretor de Conteúdo | `coreyhaines31/marketingskills` (skills `content-strategy` e `social`) | Estratégia de conteúdo, calendário e conteúdo para TikTok, Instagram e Facebook |
| Diretor de Conteúdo e Gestor de Publicação | `social-media-skills/skills` | 106 skills: pilares, calendário, validação de formatos por plataforma, fila de publicação |
| Roteirista | `vyralcontent/content-skills` | Ganchos e guiões de vídeo curto com retenção |
| Roteirista | `coreyhaines31/marketingskills` (skill `copywriting`) | Escrita de textos, com lista de vícios que denunciam texto de IA |
| Humanizador | `blader/humanizer` | Remove 26 padrões de texto de IA (baseados no guia da Wikipédia); aceita uma amostra de escrita para igualar a voz |
| Humanizador (reserva) | `Aboudjem/humanizer-skill` | 55 padrões, 5 perfis de voz e uma pontuação de 0 a 100 de "cheiro a IA" |
| Programador | `anthropics/skills` (skill `frontend-design`) | Design de sites e interfaces com carácter, sem o aspeto genérico de IA |
| Programador | `dave-vasegh/agent-skills` (skill `simple-website`) | Sites estáticos com HTML, CSS e JavaScript simples: leve, acessível, sem ferramentas de build |
| Programador | `Nikihu-a/landing-page-skill` | Página única e publicação no GitHub Pages com verificação do que ficou online |
| Programador (opcional) | `Quegenx/agent-skills` | 145 skills, incluindo conjuntos de web-ui e anti-ai-slop |
| Diretor de Receita | `Affitor/affiliate-skills` | 50 skills de marketing de afiliados: pesquisa de programas, publicação, análise e otimização |
| Diretor de Receita | `poorvith-mp/skills-marketing` | Plano de 90 dias com metas e critérios de corte, atribuição (que canal gera receita), experiências e relatório semanal |
| Diretor de Receita | `coreyhaines31/marketingskills` (skills `analytics`, `attribution`, `ab-testing`) | Medir bem, calcular em vez de estimar, testar com rigor |
| Radar de Tendências e Épocas | `social-media-skills/skills` (skills `seasonal-and-moment-marketing`, `occasion-posts`, `trend-jacking`) | Aproveitar datas e tendências sem parecer forçado |
| Radar de Tendências e Épocas | `SkillMedev/social-media-studio` (skill `social-content-calendar`) | Calendário de 4 semanas com margem de cerca de 20% para posts reativos |
| Segurança (para todas) | `skill-audit` do projeto `anysiteio/agent-skills` | Auditor estático que verifica skills antes de as instalar **[VERIFICAR]** |
| Diretor de Soluções (para explorar) | `VoltAgent/awesome-agent-skills` e o hub `iart-ai` | Catálogos grandes de skills (incluindo para vídeo de TikTok e e-commerce) |

**Ferramenta paga, fora do orçamento zero:** `ScrapeCreators/social-media-research-skills` (pesquisa de tendências, depende de um serviço pago).

**Sem equivalente encontrado, escrevemos nós:** CEO, Analista, Conformidade (afiliado Temu e conteúdo sintético) e Diretor de Soluções.

**Atenção a dois pontos antes de fixar:**
1. **Licença do Remotion:** [VERIFICAR] se o uso comercial com este projeto é permitido no plano grátis. Se não for, a reserva é o `motion-video-skill` (HTML mais ffmpeg) ou o `HandDraw` sem Remotion.
2. **Ferramentas pesadas:** vários destes exigem Node.js e ffmpeg. Isto corre no GitHub Actions (cloud), nunca no PC do dono.

---

## 9. Humanizador e Programador

### 9.1 Humanizador

**Missão:** tudo o que o público lê ou ouve soa a pessoa, não a máquina. Revê guiões, legendas, descrições e textos do site, em português de Portugal.

**Posição no ciclo:** Roteirista, depois **Humanizador**, depois Conformidade, depois Produção.

**Como trabalha:**
1. Aplica a skill `humanizer` (padrões de texto de IA) e depois a nossa skill `humanizador-pt-pt`, que adapta tudo ao português de Portugal: expressões do dia a dia, tom da personagem, frases curtas.
2. Usa `memoria/voz.md`: uma amostra de escrita do canal (2 ou 3 parágrafos reais, escritos ou aprovados pelo dono) que serve de referência de voz.
3. Varia o ritmo (frases curtas e longas), remove frases vazias e emojis usados como ícones, e evita os mesmos ganchos em dias seguidos.
4. Regista em `memoria/licoes.md` os vícios que mais apanhou, para o Roteirista melhorar na origem.

**Limites (importantes):**
- **Não inventa experiências.** Humanizar é melhorar o estilo, não acrescentar histórias pessoais falsas. Nada de "eu comprei", "eu testei", "na semana passada" se não aconteceu. A personagem 2D é uma personagem, e fala como tal.
- **Não muda factos, preços, nomes de produtos nem links.**
- **Não esconde que o conteúdo é feito com IA** quando a plataforma ou a lei exigem essa indicação. O objetivo é qualidade, não evitar deteção.
- **Não finge ser uma pessoa real** ao responder a comentários ou mensagens.
- As skills da comunidade estão em inglês: os padrões servem de guia, mas a revisão é feita no português do canal.

### 9.2 Programador

**Missão:** criar e manter o site onde o público chega depois do vídeo: o centro da empresa fora das redes.

**O site tem (versão inicial):**
- **Início:** o que é o canal, a personagem 2D e para quem é.
- **Links:** página tipo "link na bio" com botões para o Facebook, o Instagram e o TikTok. Só links reais.
- **Produtos:** lista organizada por categoria (casa, cozinha, organização...), lida do ficheiro `site/produtos.json`. Cada produto tem nome, descrição curta e link de afiliado. **Sem preços fixos** ("ver preço na loja") e sem descontos inventados.
- **Sobre:** como funciona o canal e como a empresa ganha dinheiro, em linguagem simples.
- **Rodapé obrigatório:** aviso visível de links de afiliado e política de privacidade. Se houver análise de visitas ou cookies, o aviso correspondente.

**Como trabalha:**
1. Constrói um site **estático** (HTML, CSS e JavaScript simples), que carrega depressa no telemóvel e não precisa de servidor.
2. Os produtos ficam no `produtos.json` e o design fica separado: atualizar produtos não mexe no visual.
3. Quando o CEO decide pôr ou tirar um produto, o Programador atualiza o `produtos.json` a partir do `LINKS_AFILIADOS.md`, testa os links e publica.
4. Publicação automática pelo GitHub Actions. O alojamento grátis mais simples é o GitHub Pages (em repositório público). **[VERIFICAR]** as condições atuais, e o Programador pesquisa uma reserva grátis (por exemplo Cloudflare Pages) em caso de problema.
5. Os textos do site passam pelo Humanizador antes de ficarem online.
6. O Analista usa os cliques nos botões do site para medir o que funciona.

**Limites:**
- Nunca guarda chaves ou dados pessoais no código do site.
- Nunca inventa produtos, preços, avaliações ou descontos.
- **[VERIFICAR]** nas regras do programa da Temu como os links de afiliado podem ser mostrados no site (por exemplo, se podem ser encurtados ou escondidos). Até confirmar, mostrar os links tal como a Temu os dá.
- Se o site tiver análise de visitas, cumprir as regras de privacidade da UE (aviso e consentimento quando exigidos).

---

## 10. Dinheiro, épocas e tendências

**O objetivo número 1 da empresa é gerar dinheiro.** Tudo o resto (vídeos, site, humanização) serve esse objetivo. Cada decisão do CEO tem de ser justificável com números.

### 10.1 Escada de metas de dinheiro

A meta em vigor fica em `memoria/receita.json`. Só se passa à meta seguinte quando a atual estiver cumprida.

| Meta | Comissão confirmada |
|---|---|
| 1 | 10 € |
| 2 | 20 € |
| 3 | 30 € |
| 4 | 50 € |
| 5 | 100 € |
| Seguintes | Dobrar de cada vez (200 €, 400 €...) |

**Regras:**
- Conta a **comissão confirmada**, não a pendente. O Diretor de Receita mostra sempre as duas. **[VERIFICAR]** o prazo de validação e o valor mínimo para levantar dinheiro no programa da Temu: pode haver um mínimo de levantamento, e a meta de 10 € pode ser atingida na contagem antes de ser possível levantar.
- **Custo zero:** não há despesas, por isso toda a comissão é lucro. Se alguma ferramenta passar a ter custo, o CEO substitui-a por uma grátis.
- **Referência, não promessa:** o repositório `Affitor/affiliate-skills` usa como exemplo o primeiro clique de afiliado até à semana 2 e a primeira comissão até à semana 5. A empresa trata isto como ponto de comparação. Os resultados reais dependem do tráfego e não são garantidos.
- Pontos de controlo a 30, 60 e 90 dias: o Diretor de Receita compara onde estamos com a meta e escreve a diferença.

### 10.2 Métricas do Diretor de Receita

Cliques no link, cliques por 1.000 visualizações, pedidos, comissão confirmada, comissão pendente, e receita por vídeo, por produto, por formato, por rede e por época. Tudo **calculado por script**, nunca estimado de cabeça.

### 10.3 Escada de ajuste quando a meta está atrasada

O CEO aplica por esta ordem, uma mudança de cada vez, durante 14 dias:
1. Melhorar o ponto de contacto: chamada para ação no vídeo e botão no site mais visíveis.
2. Mudar os produtos em destaque para os que mais cliques recebem.
3. Aumentar a proporção de posts com link, dentro do limite de 40%.
4. Testar ganchos e formatos novos (regra dos 10 posts por formato).
5. Aproveitar a época em curso (secção 10.4).
6. Testar uma rede diferente ou outro horário.
7. Rever o nicho ou o programa de afiliados (só depois de 60 dias de dados).

### 10.4 Radar de Tendências e Épocas

**Calendário de épocas para Portugal** (confirmar as datas de cada ano com pesquisa): Natal, Passagem de Ano, Dia de Reis, Janeiro ("ano novo, casa organizada" e saldos), Dia dos Namorados, Carnaval, Dia do Pai, Páscoa, Dia da Mãe, Santos Populares, verão e férias, regresso às aulas, Halloween, Black Friday e Cyber Monday.

O **Dia de Ação de Graças** não é celebrado em Portugal nem no Brasil. A semana relevante é a da **Black Friday**.

**Regras:**
1. **Prazo de entrega primeiro.** Só se publica conteúdo de "prenda" para uma data se o produto conseguir chegar a tempo. **[VERIFICAR]** os prazos de entrega da Temu para Portugal. Se não der, usa-se "ideias" e a época seguinte. Para a primeira fase da empresa (dezembro), o Natal pode estar demasiado perto, e o foco natural passa a ser Ano Novo, Janeiro e o Dia dos Namorados.
2. **Antecedência:** o conteúdo de cada época começa 2 a 3 semanas antes e termina no dia.
3. **Margem para o reativo:** cerca de 20% dos slots do calendário ficam livres para tendências do momento.
4. **Só tendências que combinam com o canal.** Nada de seguir qualquer moda ou data que não encaixe.
5. **Fontes grátis:** pesquisa na web, Google Trends, e o que o próprio canal já mostra funcionar (incluindo as respostas e perguntas dos seguidores).

**Site sazonal sem refazer tudo:** o Programador liga o visual a `site/epoca.json` (tema, título principal, produtos em destaque, datas de início e fim). Mudar de época é mudar esse ficheiro: cores, mensagem e destaques mudam sozinhos e voltam ao normal na data de fim. O resto do site não se toca.

### 10.5 Fidelização: o público volta porque quer

Em vez de "viciar", o objetivo é **fidelizar**: o público volta porque ganha algo.

**Usar:**
- Séries com continuidade ("parte 2 amanhã", "o apartamento do mês").
- Rotina fixa: mesmos dias e horas para formatos recorrentes.
- Valor que dá vontade de guardar e partilhar: checklists, orçamentos reais, truques úteis.
- Personagem com personalidade e história que evolui.
- Perguntas nos comentários e conteúdo que responde ao público.

**Não usar:**
- Falsa urgência ou escassez ("só hoje", "últimas unidades") quando não é verdade. Pode violar regras de publicidade da UE e das plataformas.
- Manipulação emocional, medo ou culpa para empurrar uma compra.
- Explorar vulnerabilidades do público (por exemplo, solidão ou ansiedade com dinheiro).
- Truques que prendem a pessoa contra a vontade dela.

Isto também protege as comissões: o público que confia compra mais vezes, e as plataformas castigam práticas enganosas.

---

## 11. Programas de afiliados (atualização de dezembro de 2026)

**Decisão:** o dono não conseguiu iniciar sessão no programa da Temu, por isso o programa principal passa a ser a **AliExpress (AliExpress Portals)**. A **Temu fica como reserva**: retomar mais tarde, tentando outra vez o início de sessão ou contactando o suporte do programa. Onde este ficheiro diz "Temu", lê-se "o programa de afiliados em vigor". O programa em vigor fica registado em `memoria/receita.json`, e os links em `LINKS_AFILIADOS.md` no formato `PROGRAMA | produto | link | validade do código (se houver)`.

### 11.1 O que se sabe da AliExpress (as fontes variam: confirmar no painel)

- Gratuito. A candidatura faz-se em `portals.aliexpress.com`. Algumas fontes dizem que a mesma conta de compras serve. **[VERIFICAR]**
- Comissão por categoria e por produto, e o painel mostra a taxa de cada um. Várias fontes indicam até cerca de 9%, com teto por pedido. **[VERIFICAR]**
- Duração do rastreio: as fontes não concordam (30 dias no portal próprio, 3 dias em algumas redes). **[VERIFICAR]**
- **Levantamento ("saldo"):** várias fontes indicam um mínimo de cerca de 16 $. Uma fonte indica também uma taxa fixa de cerca de 15 $ por transferência bancária internacional, o que comeria a maior parte de saldos pequenos. **[VERIFICAR]** o mínimo, as taxas e se há PayPal, antes de contar com o dinheiro.
- Por isso, o Diretor de Receita mostra três valores: **comissão confirmada**, **comissão pendente** e **valor líquido que dá para levantar**.

### 11.2 Códigos de desconto

- Usar **apenas códigos e cupões oficiais** que o programa ou o painel disponibilizam. Nunca inventar, nunca "adivinhar" códigos.
- O programa pode recusar comissões se se violarem as regras de cupões, de pesquisa paga e de tráfego incentivado. **[VERIFICAR]** as regras atuais na candidatura.
- O código do dono entra no `LINKS_AFILIADOS.md` com a data de validade. O Programador mostra a validade no site e retira o código quando expirar.

### 11.3 Escolha de produtos

- O Diretor de Receita compara no painel as taxas das categorias que encaixam no nicho (casa, cozinha, organização, gadgets) e dá prioridade às que têm mais comissão **e** mais cliques.
- **Sem cosmética nem skincare** (decisão antiga do dono).
- **[VERIFICAR]** prazos de entrega para Portugal e se o preço mostrado já inclui os direitos de importação da UE. Se o comprador tiver de pagar extra à porta, a conversão cai. O Radar de Épocas aplica a regra do prazo de entrega a ambas as lojas.

### 11.4 Candidatura

- Candidatar-se **depois** de o site e os perfis terem alguns posts, porque o programa pede a fonte de tráfego (site e redes). **[VERIFICAR]** que dados pede (perfil de publisher e, segundo algumas fontes, dados fiscais).
- Se o início de sessão falhar: tentar com a conta normal da AliExpress, outro navegador sem extensões, e depois o suporte. O Diretor de Soluções regista o que funcionou em `memoria/licoes.md`.

---

## 12. API da AliExpress (integração dos agentes)

Com a API, os agentes deixam de depender de listas feitas à mão: procuram produtos, geram links de afiliado e leem as comissões reais sozinhos.

### 12.1 Credenciais (regra de ouro)

- Guardar **só nos Secrets do GitHub**, com estes nomes: `ALIEXPRESS_APP_KEY`, `ALIEXPRESS_APP_SECRET`, `ALIEXPRESS_TRACKING_ID`. Se o painel pedir também uma assinatura ou um token de sessão, guardar da mesma forma.
- **Nunca** colar as chaves numa conversa, num ficheiro ou no código. Se alguma vez forem coladas num sítio público, gerar chaves novas no painel e apagar as antigas.

### 12.2 O que a API oferece (métodos principais)

| Função | Método | Para quê |
|---|---|---|
| Procurar produtos | `aliexpress.affiliate.product.query` | Lista por palavra-chave e categoria, com taxa de comissão e preço |
| Produtos em destaque | `aliexpress.affiliate.hotproduct.query` | Produtos com promoção e comissão especial |
| Detalhe de produto | `aliexpress.affiliate.productdetail.get` | Título, imagem, preço e comissão de um produto |
| Gerar link de afiliado | `aliexpress.affiliate.link.generate` | Transforma o link de um produto no teu link de afiliado |
| Campanhas | `aliexpress.affiliate.featuredpromo.get` | Campanhas e promoções em curso (útil para épocas) |
| Encomendas e comissões | `aliexpress.affiliate.order.list` e `order.get` | Lê as vendas e comissões reais |
| Categorias | funções de categorias da API | Descobrir as categorias que encaixam no nicho |

**[VERIFICAR]** os nomes e parâmetros exatos na documentação atual da AliExpress Open Platform antes de os usar.

### 12.3 Quem usa o quê

| Cargo | Uso |
|---|---|
| **Diretor de Receita** | Lê as encomendas e comissões reais (`order.list`) e calcula **comissão confirmada, pendente e levantável** sem trabalho manual. Compara categorias pela taxa de comissão. |
| **Programador** | Preenche o `site/produtos.json` com produtos reais, imagens, e links gerados (`link.generate`). Atualiza o site de forma automática. |
| **Radar de Épocas** | Consulta as campanhas em curso (`featuredpromo.get`) para alinhar conteúdo e site com as promoções. |
| **Diretor de Conteúdo** | Escolhe os produtos do dia entre os que têm boa comissão **e** entrega rápida. |
| **Gestor de Publicação** | Usa o link rastreado certo em cada publicação (um identificador por rede, quando possível) para o Analista saber o que funcionou. |

### 12.4 Parâmetros a usar nas pesquisas

- Entregar a **Portugal** e mostrar tudo em **euros** e em **português** (os campos de país de entrega, moeda e idioma da API). **[VERIFICAR]**
- Limitar o **prazo de entrega** quando a API o permitir, para respeitar a regra de prazo das épocas.
- Pedir os campos de **comissão** e **preço** e ordenar pelos produtos que juntam comissão e vendas.
- Fazer **cache** dos resultados do dia e respeitar os limites de pedidos da API.

### 12.5 Código

- Podem usar-se bibliotecas da comunidade (por exemplo `python-aliexpress-api` ou `py-aliexpress-affiliate`) ou chamadas diretas com assinatura. O Engenheiro (Jules) verifica qual está mantida, lê o código e **fixa a versão**, seguindo a secção 5.
- Se a API falhar, o site continua com o último `produtos.json` válido e o Diretor de Soluções aplica a escada da secção 7.

### 12.6 Regras

- **Sem preços fixos no site.** Se se mostrar preço, tem de ser atualizado todos os dias e indicar a data. **[VERIFICAR]** os termos de utilização da API sobre mostrar preços e imagens.
- Só usar links gerados pela API ou pelo painel. Nunca mexer na estrutura do link.
- Códigos de desconto: só os oficiais (secção 11.2).

### 12.7 Primeira tarefa para o Jules (teste de ligação)

```
Cria um script scripts/aliexpress_teste.py e um fluxo manual do GitHub
Actions (workflow_dispatch) que, com os Secrets ALIEXPRESS_APP_KEY,
ALIEXPRESS_APP_SECRET e ALIEXPRESS_TRACKING_ID:
1. Procura 5 produtos para "organizador de cozinha", com entrega para
   Portugal, em euros e em português.
2. Gera o link de afiliado de cada um.
3. Lê a lista de encomendas dos últimos 30 dias (pode vir vazia).
4. Guarda o resultado em site/produtos.json e um resumo em
   memoria/teste_api.md, sem escrever nenhuma chave em ficheiros ou logs.
Se algum método falhar, regista o erro exato em memoria/teste_api.md e
tenta a alternativa antes de parar.
```

---

## 13. Redes e página de links (atualização de dezembro de 2026)

### 13.1 Estado das redes

| Rede | Estado | Papel |
|---|---|---|
| Instagram | Criada | Publicação automática pelo Buffer |
| TikTok | Criada | Publicação automática pelo Buffer (confirmar se publica direto ou só com lembrete) |
| Facebook | **Fora por agora.** O problema de publicação aconteceu na automação anterior, e o dono preferiu não arriscar | Pode voltar mais tarde, e a lista da secção 13.2 serve se voltar |
| X (antigo Twitter) | Escolhido pelo dono em vez do Reddit (que tinha trocado o Facebook) | Publicação pelo Buffer, só posts originais (ver 13.3). **[VERIFICAR]** se o plano grátis do Buffer permite ligar o X como terceiro canal |
| Reddit | **Fora.** O dono trocou-o pelo X | Não usar |

### 13.2 Facebook (só se voltar): o que verificar quando o Buffer não publica

O Diretor de Soluções percorre esta lista por ordem e regista o que funcionou em `memoria/licoes.md`:

1. O canal tem de ser uma **Página** do Facebook. O Buffer não liga perfis pessoais.
2. A ligação ao Buffer tem de ser feita com o perfil pessoal que é **Administrador com controlo total** da Página.
3. Ao ligar, **aceitar todas as permissões para todas as Páginas**, mesmo as que não vão para o Buffer.
4. Ter a **autenticação de dois fatores** ligada na conta do Facebook.
5. Completar a **autorização de publicação da Página** (confirmação de identidade) que a Meta possa estar a exigir.
6. No Buffer: Manage Channels, selecionar o canal e **atualizar a ligação** (refresh). Se não resolver, **reautorizar** a ligação entre o Facebook e o Buffer.
7. Ver se a Meta pôs **limitações na conta** (iniciar sessão no facebook.com e seguir os avisos) e se não foi atingido o limite diário de publicações.
8. Confirmar se a Página está publicada e se o post aparece no facebook.com, apesar de o Buffer mostrar erro.

**Se nada resolver:** o CEO deixa o Facebook para depois e usa o terceiro canal grátis do Buffer para o X (secção 13.3), mantendo a automação a funcionar em Instagram e TikTok.

O plano grátis do Buffer tem 3 canais ligados ao mesmo tempo e um limite de 8 canais diferentes por rede ao longo da vida da conta, por isso não criar e apagar Páginas à toa.

### 13.3 X (antigo Twitter): como usar sem ser suspenso

Escolha do dono: o X substitui o Reddit. O Reddit sai do projeto.

**O que as regras do X permitem** (confirmar nas páginas oficiais, que mudam):
- **Agendar posts originais** através de ferramentas ligadas pela autorização oficial do X, como o Buffer. É o que a empresa faz.
- Contas automáticas são aceites se cumprirem as regras de automação do X. As automações pelo API exigem a etiqueta "Automated". **[VERIFICAR]** se se aplica a posts agendados pelo Buffer na conta do canal, e se o dono quer pôr "feito com IA" na bio (já está nas bios).
- Links de afiliado são aceites se houver **transparência** (aviso de afiliado visível) e se os links **não enganarem**, ou seja, sem redirecionamentos escondidos.

**O que a empresa nunca faz no X:**
- **Nada de respostas automáticas**, de menções a utilizadores, de mensagens diretas automáticas, de gostos ou reposts automáticos, nem de seguir e deixar de seguir em massa. A empresa só publica posts originais.
- **Nada de responder a posts de outras pessoas com links de afiliado.** É considerado spam não solicitado.
- **Nada de repetir o mesmo link muitas vezes.** O X pode filtrar contas que publicam muitos links duplicados. O Humanizador e o Diretor de Conteúdo variam o texto e os produtos.
- **Nada de volume excessivo.** Um ritmo de 1 a 3 posts por dia no X chega, e muito abaixo dos valores que se consideram de risco.
- **Nada de scraping nem de ferramentas não oficiais.** Só o Buffer (ligação oficial).

**Adaptação do conteúdo:**
- No X, o texto conta mais do que no Instagram e no TikTok: o Roteirista escreve uma versão curta (1 a 2 frases e um gancho) para acompanhar o vídeo.
- Só 1 em cada 3 posts do X leva link de afiliado, com o aviso visível.
- O link no perfil é a página `/links` do site (secção 13.4).

### 13.4 Página de links (o "link na bio")

**Decisão:** o link único em todas as bios é a **página `/links` do nosso site**, em vez de um serviço externo. Fica gratuita, sem limites, no estilo do canal, e muda com a época. O Programador faz esta página **primeiro**, antes do resto do site.

A página tem: nome e personagem do canal, botões para Instagram, TikTok e Facebook, botão "Produtos" (o resto do site) e o aviso de afiliado.

**Até o site estar no ar:** usar temporariamente um serviço grátis de link na bio, ou o link do perfil de cada rede para a outra. **[VERIFICAR]** os planos grátis atuais. Quando o site estiver no ar, trocar em todas as redes.

**Onde pôr o link (verificar as regras de cada rede):**
- **Instagram:** campo de site na bio.
- **TikTok:** o link na bio pode exigir conta Business ou um número mínimo de seguidores. **[VERIFICAR]**
- **Facebook:** campo de site da Página.
- **X:** campo de site do perfil.

### 13.5 Descrição de cada rede

Usar as bios já escritas (nome "Vida de T1", sem emojis, com aviso de afiliado visível) e o mesmo link da secção 13.4. Cada bio diz em 1 frase o que é o canal, e o aviso de que há links de afiliado.

### 13.6 Instagram no Buffer pode exigir uma Página do Facebook

O Buffer liga contas profissionais de Instagram através de uma Página do Facebook ligada a esse Instagram. **[VERIFICAR]** se o teu caso pede isso. Se pedir, cria uma Página **só para essa ligação**: não precisa de publicar nada nela, e isso não traz o Facebook de volta ao ciclo.

---

## 14. Mapa de cargos, pastas e tarefa de conversão de links

### 14.1 Mapa: quem faz o quê e onde

Cada cargo tem uma pasta de código em `agentes/` e uma pasta de skills em `skills/`. Quando se atribui uma tarefa, diz-se o **cargo** e o trabalho fica na pasta dele.

| Cargo | Pasta de código | Pasta de skills | Área |
|---|---|---|---|
| CEO | `agentes/ceo/` | `skills/ceo/` | Estratégia, metas e decisões |
| Diretor de Conteúdo | `agentes/diretor_conteudo/` | `skills/diretor_conteudo/` | Calendário, pilares e escolha de produtos |
| Roteirista | `agentes/roteirista/` | `skills/roteirista/` | Guiões |
| Humanizador | `agentes/humanizador/` | `skills/humanizador/` | Revisão de texto |
| Diretor de Arte | `agentes/diretor_arte/` | `skills/diretor_arte/` | Estilo flat 2D e cenas |
| Editor de Vídeo | `agentes/editor_video/` | `skills/editor_video/` | Montagem e exportação |
| Gestor de Publicação | `agentes/gestor_publicacao/` | `skills/gestor_publicacao/` | Buffer, fila e horários |
| Analista | `agentes/analista/` | `skills/analista/` | Métricas e relatório semanal |
| Conformidade | `agentes/conformidade/` | `skills/conformidade/` | Avisos, regras e validação final |
| Diretor de Receita | `agentes/diretor_receita/` | `skills/diretor_receita/` | Metas de dinheiro, comissões e funil |
| Radar de Tendências e Épocas | `agentes/radar/` | `skills/radar/` | Calendário sazonal e tendências |
| Programador | `agentes/programador/` | `skills/programador/` | Site, página de links e **conversão de links** |
| Diretor de Soluções | `agentes/diretor_solucoes/` | `skills/diretor_solucoes/` | Bloqueios e alternativas |
| Engenheiro (Jules) | (o repositório todo) | n/a | Construção e correção de código |

### 14.2 Tarefa: converter links normais da AliExpress em links de afiliado

**Área responsável: Programador** (código em `agentes/programador/converter_links.py`).

| Cargo | Papel nesta tarefa |
|---|---|
| Diretor de Conteúdo | Escolhe os produtos do dia e escreve os links normais em `site/produtos_entrada.txt` |
| **Programador** | Limpa cada link, gera o link de afiliado pela API e escreve `site/produtos.json` |
| Diretor de Receita | Confirma que a taxa de comissão do produto compensa e arquiva a comissão prevista |
| Conformidade | Verifica que o link é o gerado pela API e que o aviso de afiliado aparece |
| Gestor de Publicação | Usa o link de afiliado nas publicações |
| Analista | Mede cliques e comissões por link |

**Passos do Programador:**
1. Ler `site/produtos_entrada.txt` (um link por linha).
2. Limpar cada link: extrair o número do produto (entre `/item/` e `.html`) e usar só `https://pt.aliexpress.com/item/<número>.html`, sem os parâmetros de rastreio.
3. Gerar o link de afiliado com a API da AliExpress (`aliexpress.affiliate.link.generate`) e o `ALIEXPRESS_TRACKING_ID`. Se falhar, usar o link promocional devolvido pela pesquisa de produtos. **[VERIFICAR]** os nomes dos campos na documentação atual.
4. Guardar o link curto (`s.click.aliexpress.com/...`).
5. **Nunca abrir nem clicar nos links de afiliado.** Validar só pela resposta da API.
6. Ler os detalhes do produto antes de gerar o link; escrever em `site/produtos.json` (id, título, imagem, descrição, comissão, link) e registar falhas em `memoria/teste_api.md`.
7. Dar prioridade a produtos com armazém na Europa (por exemplo `ship_from` = FR).
8. Não escrever chaves em ficheiros nem em logs.

### 14.3 Prompt para o Jules (área: Programador)

```
Trabalha como o cargo "Programador" descrito em organigrama-e-ceo.md
(secções 9.2 e 14). Cria agentes/programador/converter_links.py e um
fluxo manual do GitHub Actions. O Diretor de Conteúdo escreve links
normais da AliExpress em site/produtos_entrada.txt (um por linha). Para
cada um: limpa o link (só https://pt.aliexpress.com/item/<número>.html),
gera o link de afiliado com a API da AliExpress
(aliexpress.affiliate.link.generate) usando ALIEXPRESS_TRACKING_ID e,
se falhar, usa o link promocional da pesquisa de produtos. Nunca abras
nem cliques nos links de afiliado. Escreve site/produtos.json (id,
título, imagem, comissão, link), dá prioridade a produtos com armazém
na Europa e regista falhas em memoria/teste_api.md. Não escrevas chaves
em ficheiros nem em logs.
```

### 13.7 Frase para o Jules (Fase 5, atualizada)

Substitui a frase da Fase 5 do prompt anterior por esta:

```
Fase 5: produção de vídeo 2D flat e publicação pelo Buffer em Instagram,
TikTok e X. O Facebook e o Reddit estão fora. No X, só posts originais:
sem respostas, mensagens diretas, gostos, reposts nem seguir
automáticos, e sem repetir o mesmo link.
```

---

## 15. Atualização: o Jules encerra (dezembro de 2026)

O Google anunciou que o **Jules fecha a 31 de dezembro de 2026** (só leitura desde 11 de novembro). Onde este ficheiro diz "Jules", lê-se **Engenheiro**, e os prompts para o Jules (secções 6, 12.7 e 14.3, e a Fase 5 da secção 13.7) deixam de se aplicar.

**Como funciona agora:**
- **Construção inicial:** feita com o assistente de chat, que escreve os ficheiros do repositório. O dono carrega-os para o GitHub. Não há limite de "15 tarefas por dia".
- **Dia a dia:** corre no GitHub Actions com scripts Python e o Gemini. Não precisa de nenhum agente de código.
- **Correções:** o Diretor de Soluções regista cada falha em `memoria/licoes.md`. Quando algo precisar de código novo, o dono pede ao assistente de chat, que corrige e devolve o ficheiro.
- **Alternativas se um dia for preciso um agente de código na cloud:** o Antigravity (sucessor do Google; limites e preço por **[VERIFICAR]**), ou o OpenCode/Cline com chaves grátis próprias (os limites são dos modelos, não da ferramenta).

**Estado do repositório (pacote `vida-de-t1-fase1-2`):**
- Fase 1 feita: `AGENTS.md`, estrutura de pastas e ficheiros de memória.
- Fase 2 escrita e testada sem rede: `agentes/programador/converter_links.py` e o fluxo `.github/workflows/converter_links.yml`. A ligação real à API da AliExpress ainda não foi testada.

---

## 16. Roteador de modelos de IA

Todos os agentes chamam um só ponto: `agentes/comum/llm.py`. Ele tenta **Gemini, depois OpenRouter, depois NVIDIA** (ordem e nomes em `memoria/modelos.json`). Se um modelo falhar (limite, modelo retirado, erro), passa ao seguinte. Se a chave de um fornecedor for inválida, salta o fornecedor.

- **Segredos novos:** `OPENROUTER_API_KEY` e `NVIDIA_API_KEY` (além de `GEMINI_API_KEY`).
- **Privacidade:** nunca enviar chaves nem dados pessoais. Os modelos grátis podem guardar os pedidos. Só guiões e textos públicos.
- **Modelos mudam:** o Diretor de Soluções atualiza `memoria/modelos.json` quando um modelo desaparecer, e pode listar os modelos existentes com `descobrir_modelos()`. **[VERIFICAR]** os nomes atuais e os limites grátis de cada fornecedor.
- **Registo:** cada resposta indica que modelo respondeu, para o Analista medir qual falha mais.
