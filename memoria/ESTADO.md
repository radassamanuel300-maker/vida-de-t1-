# Estado (7 de dezembro de 2026)

- Fase 1 (estrutura): feita e no GitHub.
- Fase 2 (conversão de links da AliExpress): funciona de ponta a ponta. Lê título, imagem e comissão, e gera o link de afiliado. A descrição não vem na API e fica `null`. O formato de `site/produtos_entrada.txt` é `link | categoria | quente`.
- Fase 3 (site): feita. Loja versão 2 no GitHub Pages, em amarelo e branco, com a mascote Mikey, categorias e etiqueta Quente. Endereço: https://radassamanuel300-maker.github.io/vida-de-t1-/ (domínio próprio por decidir).
- Roteador de modelos (`agentes/comum/llm.py`): escrito e testado sem rede. `memoria/modelos.json` atualizado a 7 de dezembro (Gemini: gemini-3.5-flash-lite e gemini-3.8-flash).
- Teste dos serviços de IA (`scripts/testar_servicos.py` e fluxo "Testar servicos"): por correr. A versão com os nomes escritos dentro do script é substituída por uma que lê `memoria/modelos.json`.
- Buffer: chave guardada, por testar. Instagram, TikTok e X por confirmar ligados.
- Fases 4, 5 e 6 (agentes, vídeo e ciclos automáticos): por fazer.
