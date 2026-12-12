# Posts de divulgação (um por módulo)

Ritmo sugerido: um post a cada 7 a 10 dias, na ordem abaixo. Cada post abre com o problema, mostra um número, admite um erro e termina com o link. Anexe a imagem indicada. Ajuste o tom para o seu. O link já aponta para o site publicado.

## Post 1: Fluxo de caixa projetado com conferência da previsão

**Imagem:** `modulos/fluxo_caixa/imagens/fluxo_projetado_28_dias.png`

```text
Uma projeção de caixa sem erro medido é só uma opinião com gráfico.

Projeta o saldo dos próximos 28 dias em três cenários, mede quanto a previsão errou semana a semana e simula uma compra à vista contra parcelada.

→ 96,8% acerto da previsão semanal de vendas
→ R$ 1.666,69 erro médio do saldo no fim da semana
→ 100% dos saldos negativos reais foram alertados

O que eu aprendi: a faixa de cenários que desenhei cobre só 58% dos saldos reais. Está publicado como limitação.

Dados 100% sintéticos, com testes e as limitações no README.
Código e medições: https://danielporteirinha-design.github.io/portfolio-modulos-dados/

#AnáliseDeDados #Automação #Python #PowerBI #IA
```

## Post 2: Leitura de nota fiscal: pareamento de itens com o cadastro

**Imagem:** `modulos/nota_fiscal/imagens/tela_conferencia_da_nota.png`

```text
Digitar nota fiscal item por item é lento. Deixar a IA chutar o produto é pior.

Casa cada item da nota com o produto do cadastro, aprende o que o operador confirma e se recusa a chutar quando há dúvida.

→ 99,9% precisão das sugestões exibidas
→ 100% dos itens têm o produto certo entre as 3 opções
→ 0 preços ou custos vindos da IA

O que deu errado: na primeira medição, a pontuação saturava e as sugestões erradas eram todas empates. A regra de empate nasceu daí.

Dados 100% sintéticos, com testes e as limitações no README.
Código e medições: https://danielporteirinha-design.github.io/portfolio-modulos-dados/

#AnáliseDeDados #Automação #Python #PowerBI #IA
```

## Post 3: Custo e preço de venda a partir da nota

**Imagem:** `modulos/custo_preco/imagens/tela_proposta_de_preco.png`

```text
O fornecedor aumentou o custo e o preço de venda ficou parado. Ninguém percebeu.

Calcula o custo unitário de cada item da nota, mede a margem e propõe o preço de venda, sem gravar nada sem confirmação e sem aceitar custo suspeito.

→ 23/23 erros de embalagem barrados antes de virar preço
→ 34,3% margem média da política B2 (meta 33,8%)
→ 34,8% margem média da revisão trimestral (A)

O que deu errado: na minha simulação, a proposta por nota não ganhou da revisão trimestral em margem. O ganho está em outro lugar, e eu publiquei o resultado como saiu.

Dados 100% sintéticos, com testes e as limitações no README.
Código e medições: https://danielporteirinha-design.github.io/portfolio-modulos-dados/

#AnáliseDeDados #Automação #Python #PowerBI #IA
```

## Post 4: Cadastro de imagem de produto

**Imagem:** `modulos/cadastro_imagem/imagens/antes_e_depois.png`

```text
Foto de produto tirada no balcão polui qualquer catálogo.

Barra foto ruim com motivo, recorta o produto do fundo e padroniza a imagem em 800×800, tudo localmente.

→ 23/23 defeitos barrados com o motivo certo
→ 34/37 recortes com IoU ≥ 0,90
→ 0,99 IoU mediano do recorte

O que deu errado: meu limiar de nitidez era um palpite e reprovou 27% das fotos boas. Passei a calibrar em um lote separado.

Dados 100% sintéticos, com testes e as limitações no README.
Código e medições: https://danielporteirinha-design.github.io/portfolio-modulos-dados/

#AnáliseDeDados #Automação #Python #PowerBI #IA
```

## Post 5: IA em câmeras de monitoramento, com privacidade por padrão

**Imagem:** `modulos/cameras/imagens/anonimizacao_antes_depois.png`

```text
Câmera com IA não precisa guardar o rosto de ninguém.

Anonimiza pessoas no próprio computador, conta fluxo e fila sem guardar imagem e trata a verificação por foto como indício para revisão humana. Sem reconhecimento facial.

→ 97% dos pixels de pessoa cobertos com detector de 95% de acerto
→ 187 → 7 minutos em alerta de fila, 1 caixa contra 2
→ 0 imagens de pessoas reais e rostos identificados

Limite importante: nenhuma margem de segurança cobre uma pessoa que o detector não viu. Por isso a retenção de imagens tem que ser curta.

Dados 100% sintéticos, com testes e as limitações no README.
Código e medições: https://danielporteirinha-design.github.io/portfolio-modulos-dados/

#AnáliseDeDados #Automação #Python #PowerBI #IA
```
