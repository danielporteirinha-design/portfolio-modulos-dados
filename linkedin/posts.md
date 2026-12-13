# Posts de divulgação (um por módulo)

Ritmo sugerido: um post a cada 7 a 10 dias, na ordem abaixo. Cada post abre com o problema, mostra um número, admite um erro e termina com o link. Anexe a imagem indicada. Ajuste o tom para o seu. O link já aponta para o site publicado.

## Post 1: Leitura de nota fiscal: pareamento de itens com o cadastro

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

## Post 2: Custo e preço de venda a partir da nota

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

## Post 3: IA em câmeras de monitoramento, com privacidade por padrão

**Imagem:** `modulos/cameras/imagens/anonimizacao_antes_depois.png`

```text
A câmera avisa o gestor no celular. Quem decide é ele.

IA sobre as câmeras do caixa: marca possíveis erros e furtos na gaveta e avisa o gestor por notificação no celular, para ele conferir as imagens e decidir. A IA só indica. Este módulo publica a parte medida com dados sintéticos: anonimização, contagem e verificação com três estados.

→ 97% dos pixels de pessoa cobertos com detector de 95% de acerto
→ 187 → 7 minutos em alerta de fila, 1 caixa contra 2
→ 0 imagens de pessoas reais e rostos identificados

Limite importante: nenhuma margem de segurança cobre uma pessoa que o detector não viu. Por isso a retenção de imagens tem que ser curta.

Dados 100% sintéticos, com testes e as limitações no README.
Código e medições: https://danielporteirinha-design.github.io/portfolio-modulos-dados/

#AnáliseDeDados #Automação #Python #PowerBI #IA
```
