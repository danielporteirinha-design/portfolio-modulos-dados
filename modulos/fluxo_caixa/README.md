# Módulo 1: Fluxo de caixa projetado com conferência da previsão

> Todos os dados deste repositório são **sintéticos** (gerados com semente fixa). Nada aqui representa empresa, cliente, fornecedor ou pessoa real.

Projeta o saldo dos próximos 28 dias em três cenários, mede quanto a previsão errou semana a semana e simula uma compra à vista contra parcelada.

## Problema

Saber se o caixa aguenta as próximas semanas, e quanto confiar nessa previsão. Uma projeção sem erro medido é só uma opinião com gráfico.

## O que o módulo faz

- Projeta o saldo diário a partir de recebíveis por forma de pagamento (prazo e taxa vêm de cadastro, não do código), compras previstas e despesas de calendário.
- Gera três cenários: cauteloso (−5% nas vendas), provável e otimista (+5%).
- **Conferência da previsão:** a cada domingo, prevê a semana seguinte só com os dados disponíveis até ali e compara com o realizado (backtest).
- Simulador de compra: compara pagar à vista ou parcelado sobre o saldo projetado, com o menor saldo, os dias no vermelho e um veredito em uma frase.
- **Versão interativa** (`docs/interativo.html`): o visitante escolhe a semana de corte, o horizonte e os cenários, compara com o realizado e simula uma compra, tudo no navegador. O simulador em JavaScript é testado contra o Python (20 casos).
- **Telas reais do sistema** (computador e celular), geradas com dados fictícios: ver `comum/telas_do_sistema.md`.

## Regras de projeto

- Venda prevista de um dia = média dos mesmos dias da semana nas 4 últimas semanas (regra simples e auditável).
- **Sem vazamento de futuro:** há um teste automático que altera os dados posteriores ao corte e exige que a projeção não mude.
- Horizonte além do calendário conhecido e histórico insuficiente geram erro com mensagem clara, não um número inventado.
- O simulador só lê e calcula: não grava nada.

## Como é medido

Backtest semanal: no domingo, prevê a semana seguinte com os dados disponíveis até aquele dia e compara com o realizado.

## Resultado (dados sintéticos)

| Medida | Valor |
|---|---|
| Semanas avaliadas no backtest | 64 |
| Acerto da previsão de vendas (semanal) | 96,8% |
| Erro da previsão de vendas (diário, WAPE) | 6,6% |
| Erro médio absoluto do saldo no fim da semana | R$ 1.666,69 (3,5% das vendas semanais) |
| Viés do saldo (média dos erros) | R$ -4,33 |
| Saldos reais dentro da faixa cauteloso–otimista | 57,8% |
| Alertas de saldo negativo emitidos / ocorridos | 10 / 7 (precisão 70%, revocação 100%) |
| Simulador: compra de R$ 9.000,00 em 3x a 2% a.m. | à vista: menor saldo R$ -6.049,84 (6 dias negativos); parcelado: menor saldo R$ 1.667,71. Veredito: Parcelar: à vista aperta o caixa e o parcelado não. |

Os números acima vêm de `resultados/metricas.json`, regenerado a cada execução.

## Imagens

![Fluxo de caixa projetado em 28 dias com três cenários](imagens/fluxo_projetado_28_dias.png)
*Uso: saldo realizado, projeção provável e faixa cauteloso–otimista, com o menor saldo destacado.*

![Previsão de vendas contra realizado por semana](imagens/previsao_vs_realizado.png)
*Medição: previsão contra realizado, semana a semana.*

![Erro do saldo projetado no fim da semana](imagens/erro_saldo_fim_semana.png)
*Medição: erro do saldo projetado, em reais, a cada semana do backtest.*

![Simulador de compra à vista contra parcelada](imagens/simulador_compra.png)
*Uso: efeito da compra à vista e da parcelada sobre o saldo projetado.*

## Limitações e o que falta

- **A data do gráfico e a do simulador foram escolhidas para ilustrar** (a do fluxo é a de menor saldo cauteloso entre as 8 últimas semanas; a do simulador é uma em que a decisão muda, 2026-02-15). Não são datas típicas. As métricas de backtest, ao contrário, cobrem todas as 64 semanas.
- A faixa cauteloso–otimista (±5%) é estreita: contém só 58% dos saldos reais. Uma faixa calibrada pelo erro histórico seria o próximo passo.
- Dos 10 alertas de saldo negativo, 3 foram falsos alarmes (precisão 70%).
- Dados sintéticos com sazonalidade semanal simples; não modela feriados, festas nem mudanças de preço.

## Stack

Python, pandas, NumPy, Matplotlib, pytest

## Como rodar

```bash
pip install -r ../../requisitos.txt
python executar.py            # gera dados, métricas e imagens
python -m pytest -q testar.py  # testes
```
