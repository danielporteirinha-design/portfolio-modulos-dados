# Módulo 2: Leitura de nota fiscal: pareamento de itens com o cadastro

> Todos os dados deste repositório são **sintéticos** (gerados com semente fixa). Nada aqui representa empresa, cliente, fornecedor ou pessoa real.

Casa cada item da nota com o produto do cadastro, aprende o que o operador confirma e se recusa a chutar quando há dúvida.

## Problema

Digitar nota fiscal item a item é lento e gera erro. O difícil não é ler o texto: é saber que “REFR 350ML LATA” e “CC SEM AÇÚCAR 200ML VD” são produtos que já existem no cadastro, e quantas unidades vêm na caixa.

## O que o módulo faz

- Normaliza a descrição da nota (sem acento, abreviaturas do comércio), extrai tamanho, embalagem e fator de caixa (C/12, 6X) e pontua cada produto do cadastro.
- Lembra a ligação por fornecedor: a próxima nota do mesmo fornecedor já chega ligada.
- **Empate no topo não pré-preenche:** quando dois candidatos têm a mesma pontuação, o operador escolhe entre as opções.
- Contrato e proteções da camada de IA (`camada_ia.py`), usada quando o pareamento determinístico não basta.
- **Acompanha e historia o trabalho da IA** (`historico_ia.py`): cada sugestão e cada decisão humana viram um evento num registro só de acréscimo, encadeado por hash, com painel mensal de taxa de correção e alerta.
- **Quadros para vídeo** (`quadros/`): 16 quadros 1920×1080 com dados fictícios e tarjas, mais `roteiro_quadros.md` com duração, texto na tela e narração.

## Regras de projeto

- **Preço e custo nunca vêm da IA:** o pedido ao modelo não contém valores e qualquer campo monetário na resposta é descartado.
- A IA só pode escolher produtos do catálogo enviado; id fora do catálogo é descartado.
- Dúvida nunca vira palpite: confiança abaixo do limite vira “sem sugestão”. Resposta inválida nunca derruba a tela.
- Se a IA falhar ou não estiver configurada, o pareamento determinístico assume (a tela nunca fica pior).
- A decisão final é sempre do operador.

## Como é medido

O operador simulado confirma o item certo a cada linha; o sistema memoriza (fornecedor, descrição). Comparam-se as metades inicial e final.

## Resultado (dados sintéticos)

| Medida | Valor |
|---|---|
| Notas, itens e itens novos (não existem no cadastro) | 120 notas. 1.175 itens. 93 novos |
| Pareamento puro (sem memória): acerto do 1º candidato / está entre os 3 primeiros | 95,8% / 100,0% |
| Sugestões exibidas: precisão | 99,9% (antes da regra de empate: 96,3%) |
| Itens que chegam pré-preenchidos | 86,6% (antes da regra: 93,6%) |
| Sugestões erradas na tela (1ª → 2ª metade das notas) | 0,0% → 0,2% (antes: 3,4% → 3,6%) |
| Itens ambíguos que mostram as opções em vez de chutar | 7,0% |
| Itens novos que não receberam sugestão errada (1ª aparição) | 100% de 5 |
| Fator de caixa extraído corretamente (quando a descrição traz a dica) | 100% de 443 itens (615 vêm em caixa ou fardo) |

Os números acima vêm de `resultados/metricas.json`, regenerado a cada execução.

## Imagens

![Tela de conferência de uma nota com a origem de cada sugestão](imagens/tela_conferencia_da_nota.png)
*Uso: cada linha mostra de onde veio a sugestão (memória, pareamento, empate ou sem sugestão).*

![Curva de aprendizado do pareamento ao longo das notas](imagens/curva_de_aprendizado.png)
*Medição: evolução dos itens pré-preenchidos corretamente ao longo das 120 notas.*

![Distribuição da pontuação do pareamento para itens certos, errados e novos](imagens/distribuicao_pontuacao.png)
*Medição: separação entre acertos, erros e itens novos pela pontuação.*

![Trecho do registro de decisões com a única correção do período em destaque](imagens/registro_encadeado.png)
*Acompanhamento: cada linha guarda o hash da anterior; a memória do fornecedor errou uma vez e o operador corrigiu.*

![Taxa de correção mensal das sugestões com limite de alerta de 3%](imagens/painel_mensal_da_ia.png)
*Acompanhamento: taxa de correção por mês, com a contagem de decisões do operador.*

## Limitações e o que falta

- **O acompanhamento é simulado:** as decisões do operador são geradas pela simulação (confirma o certo, corrige o errado). O painel nunca disparou alerta; o disparo é coberto por teste, não por dado. O hash torna a adulteração detectável, mas não é assinatura digital nem prova jurídica.
- **A primeira medição revelou uma falha:** a pontuação saturava em 1,00 e as 40 sugestões erradas (de 876) eram todas empates no topo. A regra de empate foi criada a partir disso: a precisão subiu de 96,3% para 99,9%, e o custo foi ter menos itens pré-preenchidos (93,6% → 86,6%).
- A regra de empate é uma regra de princípio (sem parâmetro ajustado), mas foi descoberta e avaliada nos mesmos dados sintéticos; com notas reais os números serão diferentes.
- O operador simulado sempre confirma o item certo; operadores reais erram e se cansam. As descrições são geradas por regras de abreviação, mais regulares que notas reais.
- **Este repositório não lê a foto da nota.** Ele parte do texto já extraído e demonstra o pareamento e o contrato da camada de IA (que aqui não chama nenhum modelo).
- Atualização de custo e preço de venda: ver o módulo 3.

## Stack

Python, pandas, Matplotlib, pytest

## Como rodar

```bash
pip install -r ../../requisitos.txt
python executar.py            # gera dados, métricas e imagens
python -m pytest -q testar.py  # testes
```
