# Módulo 5: IA em câmeras de monitoramento, com privacidade por padrão

> Todos os dados deste repositório são **sintéticos** (gerados com semente fixa). Nada aqui representa empresa, cliente, fornecedor ou pessoa real.

IA sobre as câmeras do caixa: marca possíveis erros e furtos na gaveta e avisa o gestor por notificação no celular, para ele conferir as imagens e decidir. A IA só indica. Este módulo publica a parte medida com dados sintéticos: anonimização, contagem e verificação com três estados.

## Problema

Erro de troco, gaveta aberta fora de hora e diferença de caixa passam despercebidos no meio da correria, e ninguém assiste a todas as câmeras o dia inteiro. O gestor só descobria no fechamento. Câmeras também geram imagem de clientes e de funcionários, então o desenho precisa de privacidade e de revisão humana.

## O que o módulo faz

- **Aviso ao gestor (uso no sistema real, descrito aqui e não medido):** a IA marca um possível erro ou furto no caixa e na gaveta, uma notificação push chega ao celular do gestor, e ele confere as imagens e decide.
- **Anonimização (medida aqui):** pixeliza em grade toda pessoa detectada, com margem de segurança, antes de o quadro sair do computador local.
- **Contagens (medidas aqui):** trabalha só com contagens por minuto e dispara alerta quando a zona do caixa passa do limite por alguns minutos seguidos.
- **Verificação por foto:** contrato com três estados (feito, não feito, não deu para ver) e proteções para a resposta de um modelo.

## Regras de projeto

- **Não existe reconhecimento facial neste repositório.** Nenhuma função identifica quem é a pessoa.
- Nenhuma imagem de pessoa real é usada: as cenas são silhuetas abstratas geradas por código.
- Dúvida vira “não deu para ver”; “não feito” é indício para revisão humana, nunca prova, e nunca aplica penalidade sozinho.
- Resposta inválida do modelo nunca quebra o fluxo.
- Fila e fluxo guardam apenas contagens por minuto.

## Como é medido

Anonimização: pixels de pessoa (gabarito) cobertos / pixels de pessoa. Fila: minutos acima do limite e espera por cliente na mesma série de chegadas. Verificação: cobertura x erro ao variar o limite.

## Resultado (dados sintéticos)

| Medida | Valor |
|---|---|
| Pixels de pessoa anonimizados, margem de 20% e erro de posição de 6% | detector que acerta 90%: 91,2% · 95%: 96,8% · 99%: 98,9% |
| Detalhe fino restante nas caixas / quadro fora delas | 12% do original / idêntico |
| Minutos em alerta de fila (dia simulado) | 1 caixa: 187 · 2 caixas: 7 |
| Espera média no caixa | 1 caixa: 8,29 min · 2 caixas: 0,32 min |
| Verificação por foto, limite 0,70 (modelo hipotético) | decide 60% das fotos e erra 4,0% das decididas (sem limite: 14,6%) |

Os números acima vêm de `resultados/metricas.json`, regenerado a cada execução.

## Imagens

![Quadro original, anonimizado e anonimizado com uma pessoa não detectada](imagens/anonimizacao_antes_depois.png)
*Uso: a mesma cena original, anonimizada e com uma pessoa não detectada (falso negativo).*

![Cobertura de pixels de pessoa por margem e por acerto do detector](imagens/cobertura_anonimizacao.png)
*Medição: cobertura de pixels de pessoa em função da margem e do acerto do detector.*

![Fila no caixa ao longo do dia com 1 e com 2 caixas](imagens/fila_no_caixa.png)
*Uso e medição: fila ao longo do dia e minutos em alerta por hora, com 1 e com 2 caixas.*

![Troca entre fotos decididas e erro ao variar o limite de confiança](imagens/limite_de_confianca.png)
*Medição: como o limite de confiança troca cobertura por erro (modelo hipotético).*

## Limitações e o que falta

- **O detector é simulado.** A demonstração mede a anonimização dado um detector imperfeito, não mede um modelo de visão computacional. Em produção, o detector é um modelo pronto de detecção de objetos rodando no computador local.
- **A margem não resolve pessoa não detectada:** com um detector de 90% de acerto, só 91% dos pixels de pessoa ficam cobertos, mesmo com margem de 20%. Por isso a retenção de imagens deve ser curta e o acesso restrito, independentemente da anonimização.
- A anonimização remove o detalhe fino (rosto, traços), mas o formato grosseiro da silhueta, na escala do bloco, continua visível.
- A curva do limite de confiança usa um modelo hipotético (acerto bruto de 85%). Ela mostra o raciocínio para escolher o limite, não o desempenho de um modelo real.
- **Uso real exige avaliação jurídica** (LGPD: finalidade, base legal, aviso de monitoramento, retenção, regras para funcionários). Este repositório não é aconselhamento jurídico.

## Stack

Python, Pillow, NumPy, pandas, Matplotlib, pytest

## Como rodar

```bash
pip install -r ../../requisitos.txt
python executar.py            # gera dados, métricas e imagens
python -m pytest -q testar.py  # testes
```
