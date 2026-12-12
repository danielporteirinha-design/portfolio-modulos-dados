# Vídeo institucional do portfólio (70 segundos)

Arquivo para produzir o vídeo. Contém: decisões de produção, roteiro cena a cena, narração, prompt para ferramenta de IA, prompt negativo e checklist de conformidade.
Todos os números da narração vêm de `modulos/*/resultados/metricas.json` (dados sintéticos). Se rodar `python rodar_tudo.py` e os números mudarem, atualize a narração.

## 1. Decisão de produção (leia antes de escolher a ferramenta)

| Caminho | Quando usar | Risco |
|---|---|---|
| **A. Montagem em editor de vídeo com as imagens do repositório (recomendado)** | Sempre que o vídeo mostrar gráficos, tabelas e números | Nenhum: os números continuam corretos |
| B. Vídeo generativo por IA (texto ou imagem para vídeo) | Só para abertura e fechamento atmosféricos, sem números | Ferramentas de vídeo por IA **deformam texto, números e eixos de gráfico**; nunca gere gráficos por IA |

Recomendação: usar o caminho A para as cenas 2 a 7 (animar os PNGs com zoom e deslocamento suaves) e, se quiser, o caminho B apenas para a cena 1 e a cena 8.

## 2. Ficha técnica

- **Duração:** 70 s (versão principal 16:9, 1920×1080, 30 fps) e corte vertical 9:16 de 30 s (cenas 1, 3, 6 e 8).
- **Público:** recrutadores e gestores de dados e BI, no LinkedIn.
- **Tom:** técnico, direto, de par para par. Sem exagero, sem promessa de resultado real.
- **Idioma:** português do Brasil, com **legendas queimadas** (a maioria assiste sem som).
- **Paleta (padrão visual do sistema de origem):** chocolate `#481512`, marrom-mel `#A9764F` e `#8B5F3D`, dourado `#FAC775`, fundo `#F4F5F7`, texto `#1F2937`, verde `#1E7E34`, azul `#2563EB`.
- **Tipografia:** sem serifa (Inter, Roboto ou equivalente), títulos em negrito.
- **Selo permanente no canto inferior:** “Dados sintéticos”.
- **Trilha:** instrumental discreta, sem letra, com licença comercial (biblioteca livre de direitos ou licenciada). Volume a −22 dB sob a voz.

## 3. Roteiro cena a cena

| # | Tempo | Imagem de origem | Movimento | Texto na tela | Narração |
|---|---|---|---|---|---|
| 1 | 0–7 s | Fundo chocolate `#481512` com título animado | Entrada suave das palavras | “Planilhas. Notas fiscais. Câmeras.” → “Dados viram decisão. Sem perder o controle.” | “Planilhas, notas fiscais, câmeras. Em uma padaria, tudo vira dado. O desafio é transformar isso em decisão sem perder o controle.” |
| 2 | 7–12 s | Grade com as miniaturas das 5 imagens principais | Zoom-out revelando as cinco | “5 módulos · dados sintéticos · testes · medição” | “Este portfólio reúne cinco módulos, todos reconstruídos com dados sintéticos.” |
| 3 | 12–22 s | `modulos/fluxo_caixa/imagens/fluxo_projetado_28_dias.png` | Zoom lento na faixa de cenários | “1 · Fluxo de caixa” / “28 dias, 3 cenários” / “Previsão conferida semana a semana” | “Um: fluxo de caixa. O saldo dos próximos vinte e oito dias em três cenários, com a previsão conferida semana a semana.” |
| 4 | 22–32 s | `modulos/nota_fiscal/imagens/tela_conferencia_da_nota.png` | Pan da esquerda para a direita, parando em “Operador escolhe” | “2 · Nota fiscal” / “Preço e custo nunca vêm da IA” / “Empate: a pessoa escolhe” | “Dois: nota fiscal. O sistema sugere o produto, mas preço e custo nunca vêm da IA. Se há empate, quem escolhe é a pessoa.” |
| 5 | 32–42 s | `modulos/custo_preco/imagens/tela_proposta_de_preco.png` | Zoom na linha “Revisar custo” | “3 · Custo e preço” / “23 de 23 erros de embalagem barrados” | “Três: custo e preço. Erro de embalagem na nota? Vinte e três de vinte e três barrados antes de virar preço.” |
| 6 | 42–51 s | `modulos/cadastro_imagem/imagens/antes_e_depois.png` | Pan sobre as duas fotos reprovadas e o recorte final | “4 · Cadastro de imagem” / “Foto ruim volta com o motivo” | “Quatro: cadastro de imagem. Foto ruim volta com o motivo. Foto boa sai padronizada.” |
| 7 | 51–61 s | `modulos/cameras/imagens/anonimizacao_antes_depois.png` | Cortes entre os três quadros | “5 · Câmeras com privacidade por padrão” / “Anonimização local” / “Sem reconhecimento facial” | “Cinco: câmeras com privacidade por padrão. Pessoas anonimizadas no próprio computador, e nenhum reconhecimento facial.” |
| 8 | 61–70 s | Fundo chocolate, selo “Dados sintéticos” | Texto surge e permanece | “Publiquei também o que deu errado.” / “Dados, automação e IA com controle humano” / “Daniel Sarmento · [LINK]” | “Em todos, publiquei também o que deu errado. Porque medir é o que separa automação de promessa. Daniel Sarmento. Dados, automação e IA com controle humano.” |

### Narração completa (≈ 150 palavras, ritmo calmo)

> Planilhas, notas fiscais, câmeras. Em uma padaria, tudo vira dado. O desafio é transformar isso em decisão sem perder o controle. Este portfólio reúne cinco módulos, todos reconstruídos com dados sintéticos.
> Um: fluxo de caixa. O saldo dos próximos vinte e oito dias em três cenários, com a previsão conferida semana a semana.
> Dois: nota fiscal. O sistema sugere o produto, mas preço e custo nunca vêm da IA. Se há empate, quem escolhe é a pessoa.
> Três: custo e preço. Erro de embalagem na nota? Vinte e três de vinte e três barrados antes de virar preço.
> Quatro: cadastro de imagem. Foto ruim volta com o motivo. Foto boa sai padronizada.
> Cinco: câmeras com privacidade por padrão. Pessoas anonimizadas no próprio computador, e nenhum reconhecimento facial.
> Em todos, publiquei também o que deu errado. Porque medir é o que separa automação de promessa.
> Daniel Sarmento. Dados, automação e IA com controle humano.

**Voz:** prefira a **sua própria voz** (autenticidade conta em perfil profissional). Se usar voz sintética, escolha uma voz de catálogo da ferramenta e não clone a voz de outra pessoa.

## 4. Prompt para ferramenta de vídeo ou animação com IA

Use um prompt por cena (cada uma com a imagem do repositório anexada como quadro inicial, no modo “imagem para vídeo”).

### Prompt mestre (colar no início de cada cena)

```text
Motion graphics institucional, estilo flat e limpo, fundo claro (#F4F5F7) ou chocolate (#481512),
paleta marrom-mel (#A9764F), dourado (#FAC775), verde (#1E7E34) e azul (#2563EB). Tipografia sem serifa, em negrito nos títulos.
Câmera virtual estática com movimento muito suave (zoom ou deslocamento lento de 3 a 5 por cento).
Ritmo calmo e profissional. Sem transições chamativas, sem partículas, sem brilho exagerado.
Mantenha EXATAMENTE o conteúdo da imagem anexada: não redesenhe, não traduza, não reescreva
números, rótulos, eixos ou tabelas. Não adicione pessoas, rostos, mãos nem logotipos.
```

### Prompt da cena 1 (abertura, caminho B opcional)

```text
Fundo chocolate escuro. Linhas finas de grade e pontos de dados discretos se organizando lentamente
em um gráfico de linha ascendente, depois em ícones minimalistas (planilha, nota fiscal, câmera).
Cores dourado e marrom-mel sobre chocolate. Estética de infográfico, sem objetos fotorrealistas, sem pessoas.
Duração 7 segundos, 16:9, sem texto gerado pela IA (o texto será colocado na edição).
```

### Prompt da cena 8 (fechamento, caminho B opcional)

```text
Fundo chocolate com o mesmo padrão sutil de grade da abertura. Espaço central livre para título.
Pequena animação de um selo circular dourado que se completa. Duração 9 segundos, 16:9.
Sem texto gerado pela IA, sem pessoas, sem logotipos.
```

### Prompt negativo (para todas as cenas)

```text
rosto, pessoa real, mãos, multidão, câmera de segurança com pessoas identificáveis, logotipo, marca registrada,
texto ilegível, números alterados, gráfico redesenhado, legenda gerada pela IA, marca d'água, efeito de brilho
exagerado, estilo fotorrealista, close de produto de marca, música com letra
```

## 5. Passo a passo de montagem (caminho A)

1. Importar as 5 imagens PNG listadas na tabela (use os arquivos em `modulos/*/imagens/`).
2. Montar a linha do tempo pelos tempos da seção 3, com zoom lento de 100% para 108% em cada imagem.
3. Inserir a narração, depois os textos na tela e as legendas queimadas.
4. Colocar o selo “Dados sintéticos” fixo no canto inferior em todas as cenas.
5. Exportar 1920×1080 (principal) e reenquadrar para 1080×1920 nas cenas 1, 3, 6 e 8 (corte vertical de 30 s).
6. Rever cada número exibido contra o `metricas.json` correspondente antes de publicar.

## 6. Checklist de conformidade (marque antes de publicar)

- [ ] Nenhuma pessoa real, rosto ou voz de terceiros aparece ou é clonada.
- [ ] O selo “Dados sintéticos” está visível em todas as cenas.
- [ ] Nenhum número foi gerado por IA: todos foram conferidos contra `metricas.json`.
- [ ] A trilha tem licença comercial e a licença está guardada.
- [ ] A cena 7 mostra apenas as silhuetas sintéticas do repositório (nunca imagem de câmera real).
- [ ] Não há logotipo, marca ou nome de empresa real, cliente ou fornecedor.
- [ ] A descrição do vídeo traz o link do portfólio e a frase “Dados 100% sintéticos”.
- [ ] A legenda do post não promete resultado em produção: os números são de simulação.

## 7. Texto para a descrição do vídeo

```text
Cinco módulos de dados, automação e IA com controle humano para varejo alimentício, reconstruídos do zero com dados 100% sintéticos: fluxo de caixa com previsão conferida, nota fiscal, custo e preço, cadastro de imagem e câmeras com privacidade por padrão. Cada módulo tem testes, medição do resultado e uma seção sobre o que deu errado. Código e medições: [LINK]
```
