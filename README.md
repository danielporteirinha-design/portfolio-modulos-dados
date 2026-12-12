# Portfólio de módulos: dados, automação e IA com controle humano

> Todos os dados deste repositório são **sintéticos** (gerados com semente fixa). Nada aqui representa empresa, cliente, fornecedor ou pessoa real.

Cinco módulos independentes, extraídos de problemas reais de gestão de varejo alimentício e **reconstruídos do zero com dados sintéticos**, cada um com testes, medição do resultado e uma seção de limitações. Este repositório não contém o sistema de gestão completo, nem dados, clientes ou fornecedores reais.

## Módulos

| # | Módulo | Resultado medido (dados sintéticos) |
|---|---|---|
| 1 | [Fluxo de caixa projetado com conferência da previsão](modulos/fluxo_caixa/README.md) | **96,8%** acerto da previsão semanal de vendas; **R$ 1.666,69** erro médio do saldo no fim da semana |
| 2 | [Leitura de nota fiscal: pareamento de itens com o cadastro](modulos/nota_fiscal/README.md) | **99,9%** precisão das sugestões exibidas; **100%** dos itens têm o produto certo entre as 3 opções |
| 3 | [Custo e preço de venda a partir da nota](modulos/custo_preco/README.md) | **23/23** erros de embalagem barrados antes de virar preço; **34,3%** margem média da política B2 (meta 33,8%) |
| 4 | [Cadastro de imagem de produto](modulos/cadastro_imagem/README.md) | **23/23** defeitos barrados com o motivo certo; **34/37** recortes com IoU ≥ 0,90 |
| 5 | [IA em câmeras de monitoramento, com privacidade por padrão](modulos/cameras/README.md) | **97%** dos pixels de pessoa cobertos com detector de 95% de acerto; **187 → 7** minutos em alerta de fila, 1 caixa contra 2 |

## Princípios que valem para todos os módulos

- **A IA sugere, a pessoa decide.** Preço e custo nunca vêm da IA; dúvida nunca vira palpite; resposta inválida nunca derruba a tela.
- **Medir antes de afirmar.** Cada módulo diz como o resultado é medido e publica também o que deu errado (veja a seção “Limitações” de cada README).
- **Privacidade por padrão.** Sem dados reais, sem reconhecimento facial, anonimização local, contagens em vez de imagens.
- **Erro claro em vez de número inventado.** Entrada inválida gera mensagem em português.

## Como rodar tudo

```bash
pip install -r requisitos.txt
python rodar_tudo.py            # testes e regeneração de métricas e imagens
python gerar_documentacao.py   # atualiza READMEs, site e textos a partir das métricas
```

## Estrutura

```
modulos/<modulo>/   código, dados sintéticos, resultados, imagens e testes
comum/              estilo visual compartilhado, identidade_visual.md e telas_do_sistema.md
docs/               site estático (GitHub Pages), página interativa e telas do sistema
linkedin/           textos prontos de projetos e posts
video/              roteiro e prompt do vídeo institucional
```

## O que este repositório não é

- Não é o sistema de gestão completo.
- Não usa dados, imagens ou documentos reais.
- Não identifica pessoas por rosto.
- Não é aconselhamento fiscal, contábil ou jurídico: tributos e uso de câmeras devem ser validados com o contador e com um advogado.
