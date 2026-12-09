# LEIA PRIMEIRO: Vida de T1

Este índice descreve o estado atual do código e liga aos guias do projeto.
O plano de cargos e regras continua em `organigrama-e-ceo.md`.

## O projeto
- Canal de animação 2D flat sobre morar sozinho em Portugal, em português de Portugal.
- AliExpress é o programa de afiliados ativo; Facebook e Reddit estão fora.
- As ferramentas são gratuitas e só leem Secrets do ambiente quando necessário.
- O motor usa Tool Calling com permissões por cargo e Skills em `skills/`.

## Guias
| Ficheiro | Para que serve |
|---|---|
| 01-visao-geral.md | Missão e limites do projeto |
| 02-dia-a-dia.md | Ciclo diário e semanal previsto |
| 03-cargos.md | Os 14 cargos, Skills e permissões |
| 04-dinheiro-e-metas.md | Receita, métricas e metas |
| 05-aliexpress-api-e-links.md | API e conversão de links |
| 06-redes-e-site.md | Redes sociais, Buffer e site |
| 07-modelos-de-ia.md | Fallback e Tool Calling |
| 08-seguranca-e-regras.md | Secrets, permissões e veto |
| 09-epocas-e-tendencias.md | Calendário sazonal |
| 11-problemas-e-solucoes.md | Falhas, limites e lições |
| 12-decisoes-e-historico.md | Decisões anteriores |
| 13-por-verificar-e-proximas-fases.md | Estado e verificações pendentes |
| 14-glossario.md | Termos do projeto |
| 15-registo-de-alteracoes.md | Histórico de alterações |
| arquivo/ | Guias substituídos ou de setup concluído |

## Estado técnico
| Parte | Estado |
|---|---|
| AliExpress | Conversor compatível com a entrada antiga, implementação em `tools/aliexpress.py` |
| Motor e permissões | Tool Calling, Skills carregadas pelo motor e matriz para 14 cargos |
| Conformidade | Veto local para afirmações numéricas, preços, alegações pessoais e avisos |
| Vídeo | Renderizador 9:16 cria MP4 e legendas; exige Edge TTS, Pillow e ffmpeg do sistema |
| Buffer | Cliente GraphQL preparado; publicação exige guião conforme, URL HTTPS de MP4, deduplicação e limites do X |
| Workflows | Preservados; o ciclo diário ainda não chama as etapas de vídeo e publicação |

O Buffer valida novamente cada guião aprovado pela Conformidade antes de
enviar e só recebe publicações com um URL HTTPS de MP4 renderizado. O CEO
confirma HTTP 200 antes de publicar. Os workflows atuais não instalam as novas
dependências nem disponibilizam `site/videos/`; por isso, o suporte de código
não significa publicação automática. Não se presume que Secrets estejam configurados.
