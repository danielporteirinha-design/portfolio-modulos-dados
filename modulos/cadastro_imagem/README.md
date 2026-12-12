# Módulo 4: Cadastro de imagem de produto

> Todos os dados deste repositório são **sintéticos** (gerados com semente fixa). Nada aqui representa empresa, cliente, fornecedor ou pessoa real.

Barra foto ruim com motivo, recorta o produto do fundo e padroniza a imagem em 800×800, tudo localmente.

## Problema

Foto de produto tirada no balcão vem desfocada, escura, pequena ou com fundo bagunçado. Cadastrar assim polui o cardápio e o catálogo.

## O que o módulo faz

- Filtro de qualidade: resolução mínima, nitidez (variância do laplaciano) e brilho médio. Foto reprovada volta com o motivo.
- Remoção de fundo: ajusta o plano do fundo pelas bordas, separa o produto, descarta sombras e fica com o maior componente.
- Padronização: recorte com margem, quadrado 800×800 com fundo branco e uma versão PNG transparente.

## Regras de projeto

- Tudo roda localmente: nenhuma foto é enviada a serviço externo.
- O resultado é uma proposta: o operador vê antes e depois e confirma.
- Foto reprovada nunca some em silêncio: o operador sabe o que refazer.
- O limiar de nitidez é **calibrado em um lote separado**, não nas fotos avaliadas.

## Como é medido

Qualidade: confusão entre defeito conhecido e aprovação do filtro. Recorte: IoU = área(interseção)/área(união) entre a máscara encontrada e a verdadeira.

## Resultado (dados sintéticos)

| Medida | Valor |
|---|---|
| Fotos no lote de teste | 60 (37 boas e 23 com defeito conhecido) |
| Defeitos barrados pelo filtro | 23 de 23, todos pelo motivo certo |
| Fotos boas reprovadas por engano | 0 de 37 |
| Recorte: IoU mediano contra o gabarito | 0,995 |
| Recortes com IoU ≥ 0,90 | 34 de 37 |
| Pior recorte (IoU mínimo) | 0,12 |
| Tempo por foto (mediano) | 132,1 ms |

Os números acima vêm de `resultados/metricas.json`, regenerado a cada execução.

## Imagens

![Fotos originais e padronizadas, com duas reprovadas](imagens/antes_e_depois.png)
*Uso: antes e depois, com duas fotos reprovadas e um recorte que falhou.*

![Histograma de IoU e acerto do filtro por tipo de defeito](imagens/medicao_recorte_e_filtro.png)
*Medição: qualidade do recorte (IoU) e decisões do filtro por tipo de defeito.*

## Limitações e o que falta

- **Falha de calibração registrada:** o primeiro limiar de nitidez era um palpite (60) e reprovou 10 de 37 fotos boas. A causa: a variância do laplaciano depende do conteúdo (garrafas lisas ficam em 41–60 mesmo nítidas). O limiar foi calibrado em outro lote (6,6); agora são 0 falsos alarmes.
- Os defeitos sintéticos (desfoque forte, escuro, miniatura) são fáceis de separar; com fotos reais a fronteira entre “ruim” e “aceitável” é mais difusa e o limiar precisa ser calibrado com fotos da própria operação.
- O pior recorte (IoU 0,12) ocorreu com embalagem de cor parecida com o fundo: o método só distingue o produto pela cor. Fundos muito texturizados e produtos transparentes não foram testados.
- Fotos sintéticas têm formas simples e sem texto; não representam a variedade de embalagens reais.

## Stack

Python, Pillow, NumPy, SciPy, Matplotlib, pytest

## Como rodar

```bash
pip install -r ../../requisitos.txt
python executar.py            # gera dados, métricas e imagens
python -m pytest -q testar.py  # testes
```
