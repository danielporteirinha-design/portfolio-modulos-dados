# Cards de projeto para o LinkedIn

Cada card cabe no campo de descrição do projeto. Publique um por vez (ordem sugerida abaixo), com o link do GitHub Pages e a imagem principal anexada.
Todos os números são de dados sintéticos e o card diz isso. Não retire essa frase.

## 2. Leitura de nota fiscal: pareamento de itens com o cadastro

**Imagem para anexar:** `modulos/nota_fiscal/imagens/tela_conferencia_da_nota.png`

**Texto:**

```text
Casa cada item da nota com o produto do cadastro, aprende o que o operador confirma e se recusa a chutar quando há dúvida.

Problema: Digitar nota fiscal item a item é lento e gera erro. O difícil não é ler o texto: é saber que “REFR 350ML LATA” e “CC SEM AÇÚCAR 200ML VD” são produtos que já existem no cadastro, e quantas unidades vêm na caixa.

Solução:
• Normaliza a descrição da nota (sem acento, abreviaturas do comércio), extrai tamanho, embalagem e fator de caixa (C/12, 6X) e pontua cada produto do cadastro.
• Lembra a ligação por fornecedor: a próxima nota do mesmo fornecedor já chega ligada.
• Empate no topo não pré-preenche: quando dois candidatos têm a mesma pontuação, o operador escolhe entre as opções.

Resultado medido (dados sintéticos):
• 99,9%: precisão das sugestões exibidas
• 100%: dos itens têm o produto certo entre as 3 opções
• 0: preços ou custos vindos da IA

Limitação que publiquei: O acompanhamento é simulado: as decisões do operador são geradas pela simulação (confirma o certo, corrige o errado). O painel nunca disparou alerta; o disparo é coberto por teste, não por dado. O hash torna a adulteração detectável, mas não é assinatura digital nem prova jurídica.

Stack: Python, pandas, Matplotlib, pytest

Todos os dados são sintéticos; o repositório não contém sistema, dados ou imagens reais.
```

## 3. Custo e preço de venda a partir da nota

**Imagem para anexar:** `modulos/custo_preco/imagens/tela_proposta_de_preco.png`

**Texto:**

```text
Calcula o custo unitário de cada item da nota, mede a margem e propõe o preço de venda, sem gravar nada sem confirmação e sem aceitar custo suspeito.

Problema: O custo dos fornecedores muda toda semana. Se o preço de venda não acompanha, a margem some sem ninguém perceber, e um erro de embalagem na nota (caixa com 12 lançada como unidade) pode virar um preço absurdo.

Solução:
• Custo unitário = preço da embalagem ÷ unidades por embalagem, em Decimal (sem erro de ponto flutuante).
• Preço sugerido pela margem-alvo da categoria, descontando impostos e taxa média de cartão, com arredondamento comercial para cima (…,90).
• Classifica cada item: manter, acompanhar, reajustar ou revisar custo.

Resultado medido (dados sintéticos):
• 23/23: erros de embalagem barrados antes de virar preço
• 34,3%: margem média da política B2 (meta 33,8%)
• 34,8%: margem média da revisão trimestral (A)

Limitação que publiquei: Resultado desfavorável publicado: a política B1 (proposta por nota, age só abaixo da margem mínima) teve margem menor que a revisão trimestral manual (A). Esse foi o resultado da primeira simulação. B2 foi acrescentada depois, para separar o efeito do gatilho do efeito da frequência. As três estão publicadas.

Stack: Python, `Decimal`, pandas, NumPy, Matplotlib, pytest

Todos os dados são sintéticos; o repositório não contém sistema, dados ou imagens reais.
```

## 4. Cadastro de imagem de produto

**Imagem para anexar:** `modulos/cadastro_imagem/imagens/antes_e_depois.png`

**Texto:**

```text
Barra foto ruim com motivo, recorta o produto do fundo e padroniza a imagem em 800×800, tudo localmente.

Problema: Foto de produto tirada no balcão vem desfocada, escura, pequena ou com fundo bagunçado. Cadastrar assim polui o cardápio e o catálogo.

Solução:
• Filtro de qualidade: resolução mínima, nitidez (variância do laplaciano) e brilho médio. Foto reprovada volta com o motivo.
• Remoção de fundo: ajusta o plano do fundo pelas bordas, separa o produto, descarta sombras e fica com o maior componente.
• Padronização: recorte com margem, quadrado 800×800 com fundo branco e uma versão PNG transparente.

Resultado medido (dados sintéticos):
• 23/23: defeitos barrados com o motivo certo
• 34/37: recortes com IoU ≥ 0,90
• 0,99: IoU mediano do recorte

Limitação que publiquei: Falha de calibração registrada: o primeiro limiar de nitidez era um palpite (60) e reprovou 10 de 37 fotos boas. A causa: a variância do laplaciano depende do conteúdo (garrafas lisas ficam em 41–60 mesmo nítidas). O limiar foi calibrado em outro lote (6,6); agora são 0 falsos alarmes.

Stack: Python, Pillow, NumPy, SciPy, Matplotlib, pytest

Todos os dados são sintéticos; o repositório não contém sistema, dados ou imagens reais.
```

## 5. IA em câmeras de monitoramento, com privacidade por padrão

**Imagem para anexar:** `modulos/cameras/imagens/anonimizacao_antes_depois.png`

**Texto:**

```text
Anonimiza pessoas no próprio computador, conta fluxo e fila sem guardar imagem e trata a verificação por foto como indício para revisão humana. Sem reconhecimento facial.

Problema: Câmeras geram imagem de clientes e de funcionários. O valor está em contagens e verificações pontuais (fila no caixa, bancada higienizada), não em guardar vídeo de pessoas.

Solução:
• Anonimização: pixeliza em grade toda pessoa detectada, com margem de segurança, antes de o quadro sair do computador local.
• Fluxo e fila: trabalha só com contagens por minuto e dispara alerta quando a zona do caixa passa do limite por alguns minutos seguidos.
• Verificação por foto: contrato com três estados (feito, não feito, não deu para ver) e proteções para a resposta de um modelo.

Resultado medido (dados sintéticos):
• 97%: dos pixels de pessoa cobertos com detector de 95% de acerto
• 187 → 7: minutos em alerta de fila, 1 caixa contra 2
• 0: imagens de pessoas reais e rostos identificados

Limitação que publiquei: O detector é simulado. A demonstração mede a anonimização dado um detector imperfeito, não mede um modelo de visão computacional. Em produção, o detector é um modelo pronto de detecção de objetos rodando no computador local.

Stack: Python, Pillow, NumPy, pandas, Matplotlib, pytest

Todos os dados são sintéticos; o repositório não contém sistema, dados ou imagens reais.
```
