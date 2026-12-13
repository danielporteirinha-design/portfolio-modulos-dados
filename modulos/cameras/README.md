# Módulo 4: IA em câmeras: anti-furto e anti-erro no caixa, com decisão humana

> Todos os dados deste repositório são **sintéticos** (gerados com semente fixa). Nada aqui representa empresa, cliente, fornecedor ou pessoa real.

IA sobre as câmeras do caixa que marca possíveis erros e furtos na gaveta e avisa o gestor no celular, para ele conferir as imagens e decidir. A IA só indica; este módulo publica a parte medida com dados sintéticos: anonimização e verificação com três estados.

## Problema

Erro de troco, gaveta aberta fora de hora e diferença de caixa passam despercebidos no meio da correria, e ninguém assiste a todas as câmeras o dia inteiro. O gestor só descobria no fechamento. Câmeras também geram imagem de clientes e de funcionários, então o desenho precisa de privacidade e de revisão humana.

## O que o módulo faz

- **Indício (uso no sistema real, descrito aqui e não medido):** a IA marca um possível erro ou furto no caixa e na gaveta. Ela não acusa ninguém: só marca o momento.
- **Aviso (uso no sistema real, descrito aqui e não medido):** uma notificação push chega ao celular do gestor, que confere as imagens e decide.
- **Privacidade (medida aqui):** pixeliza em grade toda pessoa detectada, com margem de segurança, antes de o quadro sair do computador local.
- **Verificação por foto (medida aqui):** contrato com três estados (feito, não feito, não deu para ver) e proteções para a resposta de um modelo.

## Regras de projeto

- **Não existe reconhecimento facial neste repositório.** Nenhuma função identifica quem é a pessoa.
- A IA só indica: é indício para revisão humana, nunca prova, e nunca aplica penalidade sozinha.
- Dúvida vira “não deu para ver”; “não feito” nunca é tratado como certeza.
- Resposta inválida do modelo nunca quebra o fluxo.
- Nenhuma imagem de pessoa real é usada neste repositório: as cenas são silhuetas abstratas geradas por código.

## Como é medido

Anonimização: pixels de pessoa (gabarito) cobertos / pixels de pessoa. Verificação por foto: cobertura x erro ao variar o limite de confiança. O aviso no celular e a detecção de erro ou furto não são medidos aqui.

## Resultado (dados sintéticos)

| Medida | Valor |
|---|---|
| Pixels de pessoa anonimizados, margem de 20% e erro de posição de 6% | detector que acerta 90%: 91,2% · 95%: 96,8% · 99%: 98,9% |
| Detalhe fino restante nas caixas / quadro fora delas | 12% do original / idêntico |
| Verificação por foto, limite 0,70 (modelo hipotético) | decide 60% das fotos e erra 4,0% das decididas (sem limite: 14,6%) |

Os números acima vêm de `resultados/metricas.json`, regenerado a cada execução.

## Imagens

![Quadro original, anonimizado e anonimizado com uma pessoa não detectada](imagens/anonimizacao_antes_depois.png)
*Uso: a mesma cena original, anonimizada e com uma pessoa não detectada (falso negativo).*

![Cobertura de pixels de pessoa por margem e por acerto do detector](imagens/cobertura_anonimizacao.png)
*Medição: cobertura de pixels de pessoa em função da margem e do acerto do detector.*

![Troca entre fotos decididas e erro ao variar o limite de confiança](imagens/limite_de_confianca.png)
*Medição: como o limite de confiança troca cobertura por erro (modelo hipotético).*

## Limitações e o que falta

- **O aviso no celular e a detecção de erro ou furto não foram medidos aqui.** Descrevem o uso no sistema real. Este repositório mede só a anonimização e a verificação com três estados.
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
