# Portfolio de modulos de dados (site publico no GitHub Pages)

Repositorio PUBLICO. Tudo o que for commitado fica visivel. Site: https://danielporteirinha-design.github.io/portfolio-modulos-dados/ (publicado a partir de `docs/`, branch `main`).

## Regras
- Dados 100% sinteticos. Nunca incluir dados, imagens ou documentos reais de empresa, cliente, fornecedor ou pessoa.
- Nunca copiar arquivos do sistema de gestao da padaria para este repositorio. Nao citar o nome da empresa.
- Nomes de arquivos e pastas: apenas letras, numeros, underscore (_) e hifen (-).
- Nunca commitar segredos (`.env`, chaves, tokens, senhas, `_diag_ssh`).
- Publicar somente quando o usuario pedir (comando `/publicar`).

## Fluxo de trabalho
- Regenerar tudo: `python rodar_tudo.py` e depois `python gerar_documentacao.py`.
- Testes: `python rodar_tudo.py --so-testes` e `node docs/js/testar_js.js`.
- O texto do site e gerado por `gerar_documentacao.py`: edite o gerador, nao o `docs/index.html`. O perfil da pagina inicial fica em `comum/pagina_inicial.html` (`docs/sobre.html` so encaminha para a inicial).

## Contexto completo
- Se existir `_handoff/handoff_portfolio.md` (pasta ignorada pelo Git, privada), leia-o antes de qualquer tarefa grande.
- Estrutura: `modulos/` (5 modulos com dados sinteticos), `docs/` (site), `comum/` (paleta e documentos), `linkedin/` (textos), `video/` (prompt).
- Publicacao: `/publicar`. Nunca publicar sem pedido do usuario.
