# Estado (atualizado após implementação da Fase 5)

- Fase 1 (estrutura): feita e no GitHub.
- Fase 2 (conversão de links da AliExpress): funciona de ponta a ponta. Lê título, imagem e comissão, e gera o link de afiliado. A descrição não vem na API e fica `null`. O formato de `site/produtos_entrada.txt` é `link | categoria | quente`.
- Fase 3 (site): feita. Loja versão 2 no GitHub Pages, em amarelo e branco, com a mascote Mikey, categorias e etiqueta Quente. Endereço: https://radassamanuel300-maker.github.io/vida-de-t1-/ (domínio próprio por decidir).
- Roteador de modelos (`agentes/comum/llm.py`): escrito e testado sem rede. `memoria/modelos.json` atualizado a 7 de dezembro (Gemini: gemini-3.5-flash-lite e gemini-3.8-flash).
- Teste dos serviços de IA (`scripts/testar_servicos.py` e fluxo "Testar servicos"): por correr. A versão com os nomes escritos dentro do script é substituída por uma que lê `memoria/modelos.json`.
- Buffer: chave guardada, por testar. Instagram, TikTok e X por confirmar ligados.
- Fase 4 (motor, permissões e fluxo de texto): implementada; os cargos de vídeo e publicação usam adaptadores do motor.
- Fase 5 (vídeo): renderizador 9:16 com Edge TTS, Pillow e ffmpeg; grava MP4/SRT em `site/videos/` e associa `url_video` ao guião sem alterar o texto aprovado.
- CEO: suporta `--etapa gerar|publicar|tudo`; a publicação exige HTTP 200 antes do Buffer.
- Integração pendente: workflows preservados por decisão; o diário ainda não instala dependências nem chama as novas etapas, e o deploy do site não inclui `site/videos/`.
- Fase 6 (ciclo automático completo): por ligar ao alojamento público e aos workflows.
