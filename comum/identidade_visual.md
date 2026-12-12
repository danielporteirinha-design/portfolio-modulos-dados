# Identidade visual do portfólio

Padrão confirmado na interface do sistema de gestão que originou os módulos (tela base, manifesto do aplicativo e logotipo). Aplicado ao site, às imagens geradas e aos quadros de vídeo. O logotipo e o nome comercial **não** são usados: só cores, tipografia e componentes.

| Papel | Cor | Uso no portfólio |
|---|---|---|
| Marca | `#A9764F` | botões, números dos módulos, barras e linhas dos gráficos |
| Marca escura | `#8B5F3D` | texto de destaque, links, títulos de seção (contraste de texto) |
| Marca suave | `#F3E9E1` | cartões de números, destaque de linha, item ativo |
| Chocolate (do logotipo) | `#481512` | cabeçalho do site, quadro de abertura do vídeo |
| Dourado (do logotipo e do sistema) | `#FAC775` / `#EF9F27` | faixa sob o cabeçalho, aviso de dados sintéticos, foco do teclado |
| Fundo / superfície / borda | `#F4F5F7` / `#FFFFFF` / `#E4E6EA` | página, cartões, divisórias |
| Texto / texto suave | `#1F2937` / `#6B7280` | corpo e legendas |
| Sucesso / informação / erro | `#1E7E34` / `#2563EB` / `#C0392B` | estados nos gráficos e quadros |

**Tipografia:** pilha de fontes do sistema (`-apple-system`, Segoe UI, Roboto, Helvetica, Arial), sem fonte externa: carrega mais rápido no celular e não depende de terceiros.
**Forma:** cartões com borda de 1 px e raio de 10 a 14 px, botões em pílula (999 px) ou raio 12 px, alvo de toque de pelo menos 44 px.
**Fonte única das cores:** `comum/estilo.py` (gráficos e quadros) e o bloco `:root` de `docs/css/site.css`.
