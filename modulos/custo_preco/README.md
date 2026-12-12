# Módulo 3: Custo e preço de venda a partir da nota

> Todos os dados deste repositório são **sintéticos** (gerados com semente fixa). Nada aqui representa empresa, cliente, fornecedor ou pessoa real.

Calcula o custo unitário de cada item da nota, mede a margem e propõe o preço de venda, sem gravar nada sem confirmação e sem aceitar custo suspeito.

## Problema

O custo dos fornecedores muda toda semana. Se o preço de venda não acompanha, a margem some sem ninguém perceber, e um erro de embalagem na nota (caixa com 12 lançada como unidade) pode virar um preço absurdo.

## O que o módulo faz

- Custo unitário = preço da embalagem ÷ unidades por embalagem, em `Decimal` (sem erro de ponto flutuante).
- Preço sugerido pela margem-alvo da categoria, descontando impostos e taxa média de cartão, com arredondamento comercial para cima (…,90).
- Classifica cada item: manter, acompanhar, reajustar ou **revisar custo**.
- Simula 52 semanas com choques de fornecedor para comparar políticas de reprecificação.

## Regras de projeto

- **Custo atípico não vira reajuste:** variação acima de 40% manda revisar a nota e a tela não exibe margem nem preço sugerido absurdos.
- O preço é uma proposta; quem grava é o operador.
- O custo vem da nota, nunca de IA.
- Entrada inválida (preço zero, embalagem 0, margem mínima maior que a meta) gera erro em português, pronto para a tela.

## Como é medido

Margem semanal ponderada por volume; % de produtos abaixo da margem mínima; receita não capturada = soma de (preço-meta - preço praticado) x unidades quando o preço está abaixo da meta.

## Resultado (dados sintéticos)

| Medida | Valor |
|---|---|
| Margem média em 52 semanas | A (revisão trimestral): 34,8% · B1: 33,2% · B2: 34,3% (meta 33,8%) |
| Produtos abaixo da margem mínima (média das semanas) | A: 0,0% · B1: 1,5% · B2: 0,1% |
| Receita não capturada contra o preço-meta no ano | A: R$ 71.415,00 · B1: R$ 163.338,00 · B2: R$ 97.843,00 |
| Alterações de preço no ano | A: 45 · B1: 13 · B2: 38 |
| Erros de embalagem injetados e barrados pela regra | 23 de 23 |

Os números acima vêm de `resultados/metricas.json`, regenerado a cada execução.

## Imagens

![Tela de proposta de custo e preço com status por item](imagens/tela_proposta_de_preco.png)
*Uso: proposta por item; o custo atípico mostra “Revisar custo” e esconde margem e preço sugerido.*

![Margem semanal em três políticas de reprecificação](imagens/margem_semanal_politicas.png)
*Medição: margem e produtos abaixo do mínimo em 52 semanas, com três choques de fornecedor.*

![Distribuição da variação de custo com o limite de 40%](imagens/protecao_erro_de_embalagem.png)
*Medição: a regra separa notas corretas de notas com erro de embalagem.*

## Limitações e o que falta

- **Resultado desfavorável publicado:** a política B1 (proposta por nota, age só abaixo da margem mínima) teve margem menor que a revisão trimestral manual (A). Esse foi o resultado da primeira simulação. B2 foi acrescentada depois, para separar o efeito do gatilho do efeito da frequência. As três estão publicadas.
- Mesmo com B2, a revisão trimestral (A) manteve margem ligeiramente maior (34,8% contra 34,3%) neste cenário. **O único benefício medido não é margem:** é a barreira contra erro de nota (23 de 23 erros injetados). Que a proposta por nota reduza o trabalho de revisão é uma hipótese que esta simulação não mede.
- A política A é favorecida de propósito: conhece o custo real de todos os itens no dia da revisão, o que na prática exigiria reler todas as notas do trimestre.
- O resultado depende das premissas de comportamento (listadas em `resultados/metricas.json`); com dados reais o comportamento do operador e dos fornecedores será outro.
- Os erros injetados são todos de ×12 (caixa lançada como unidade). A regra dos 40% só pega erro que mova o custo mais que isso; um erro menor passa, e um aumento real acima de 40% é tratado como suspeito e exige conferência.
- Margem de contribuição simplificada: não considera perdas, frete nem prazo de pagamento.

## Stack

Python, `Decimal`, pandas, NumPy, Matplotlib, pytest

## Como rodar

```bash
pip install -r ../../requisitos.txt
python executar.py            # gera dados, métricas e imagens
python -m pytest -q testar.py  # testes
```
