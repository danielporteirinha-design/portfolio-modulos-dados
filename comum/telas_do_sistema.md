# Como as telas do sistema foram geradas

As imagens em `docs/img/sistema/` são capturas da **interface real** do sistema de gestão, mas com **dados 100% fictícios**. Nenhuma captura vem do ambiente de produção.

1. Uma cópia descartável do sistema foi executada em um banco PostgreSQL vazio, criado só para isso.
2. O banco recebeu dados inventados com semente fixa: lojas, formas de pagamento, histórico de vendas, contas a pagar, despesas fixas e saldos.
3. A tela foi aberta em dois tamanhos (1366 px de largura para desktop e 390 px com toque para celular) e capturada com navegador automatizado.

Ajustes feitos **apenas na cópia descartável**, e por isso as telas podem diferir do ambiente real: o segundo fator de autenticação foi desligado para o login automatizado, e a data de início do uso real do sistema foi movida para o dia da captura para que o histórico sintético fosse lido como histórico de vendas.

Os números dessas telas **não são os mesmos** dos módulos do portfólio (`modulos/*`), que usam outro conjunto sintético. As capturas mostram como a ferramenta é apresentada ao usuário. As medições de resultado ficam nos módulos.

**Marca da empresa:** o logotipo e o nome comercial que aparecem no cabeçalho da interface foram cobertos com tarja preta opaca (`modulos/nota_fiscal/censurar_imagem.py`) antes de entrar no repositório. As demais capturas já foram recortadas fora dessa região.
