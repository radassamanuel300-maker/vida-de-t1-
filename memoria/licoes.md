# Lições (problema | o que se tentou | o que funcionou | o que evitar)

- `productdetail.get` devolveu título, imagem e comissão, mas não descrição; manter `descricao` como `null` em vez de inventar conteúdo. Intervalo de 5 s e repetição após 10 s permitiram concluir a execução.
- O renderizador grava MP4 em `site/videos/`, mas o workflow atual do site não publica essa pasta; confirmar HTTP 200 antes do Buffer e não assumir que o ciclo diário publica vídeos enquanto os workflows permanecerem intocados.

