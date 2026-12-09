# Lições (problema | o que se tentou | o que funcionou | o que evitar)

- `productdetail.get` devolveu título, imagem e comissão, mas não descrição; manter `descricao` como `null` em vez de inventar conteúdo. Intervalo de 5 s e repetição após 10 s permitiram concluir a execução.
- O renderizador grava MP4 em `site/videos/`, mas o workflow atual do site não publica essa pasta; confirmar HTTP 200 antes do Buffer e não assumir que o ciclo diário publica vídeos enquanto os workflows permanecerem intocados.


- 2026-12-09 | GitHub Pages pode falhar transitoriamente no deploy | Adicionadas até 3 tentativas do actions/deploy-pages@v4, com 15 s entre tentativas | O ciclo diário publica site/ diretamente porque o push autenticado com GITHUB_TOKEN não dispara site.yml | Não depender de um workflow separado para publicar alterações geradas pelo próprio Actions.
