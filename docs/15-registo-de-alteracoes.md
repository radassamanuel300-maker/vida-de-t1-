# 15. Registo de alterações (5 a 7 de dezembro de 2026)

Feito a partir do histórico real do Git (`git log`), não da memória. Os hashes são os códigos dos commits.

## 5 de dezembro
- Criado o repositório e carregado o `organigrama-e-ceo.md` (várias vezes apagado e readicionado até ficar certo).
- **`d88b531` primeiro envio (19 ficheiros):** `.github/workflows/converter_links.yml`, `AGENTS.md`, `agentes/` (roteador de modelos e conversor de links), `memoria/`, `site/`, `.gitignore`.
- **Conversão de links:** vários testes automáticos (`teste_api.md`). Alterações ao fluxo (`ace0dfc`, limpar chaves) e ao script (`49163cd`, `b2ba38b` esperar entre pedidos e registar erros, `1963b7e` detalhes do produto antes do link).
- **`7140f03`:** registo do resultado em `memoria/ESTADO.md` e `memoria/licoes.md`.

## 6 de dezembro
- **`b78a14c` docs:** a pasta `docs` com 15 ficheiros.
- **Site, versão 1:** `b590636` (fluxo `site.yml`, `index.html`, `redes.json`, `epoca.json`).
- **Acidente com a pasta `site`:** `d4af1d4` copiou o fluxo para dentro de `site/.github`; `78cf56a` apagou 6 ficheiros de `site/`; `6bf301e` restaurou-os; `c8ba37c` removeu a cópia a mais. Nada fora de `site/` foi apagado.
- **Loja:** `3ef3e07` (amarelo e branco, mascote `mascote.jpg`) e `5711a23` (versão 2: categorias, etiqueta Quente; o conversor passou a ler `link | categoria | quente`).
- **`ebb94dc` teste:** adicionados o fluxo `testar_servicos.yml` e o script `scripts/testar_servicos.py`.

## 7 de dezembro
- **`f7f57bd`:** `memoria/modelos.json` com os nomes novos do Gemini (`gemini-3.5-flash-lite` e `gemini-3.8-flash`), porque o `gemini-2.5-flash` foi depreciado.

## Execuções automáticas (GitHub Actions)
- "Converter links AliExpress": todas bem-sucedidas nos últimos testes.
- "Publicar site": algumas falhas (a pasta `site` apagada, e o GitHub Pages ainda por ativar). A repetição passou, e as últimas execuções foram bem-sucedidas.
- "Testar servicos": **ainda não correu**.

## O que mudou sem ter sido pedido
Só três alterações pequenas, já revistas e corretas: uma linha em `organigrama-e-ceo.md` (`1963b7e`, passos do conversor), e `memoria/ESTADO.md` e `memoria/licoes.md` (`7140f03`). Nenhuma chave foi encontrada nos ficheiros do repositório (a verificação é por padrões e não garante tudo).

## Nota sobre `memoria/modelos.json`
Nos relatórios do Copilot, o campo "chave" aparece como `[REDACTED]`. É o nome do Secret (por exemplo `GEMINI_API_KEY`) que o Copilot escondeu por precaução. **Não é uma chave real.**
