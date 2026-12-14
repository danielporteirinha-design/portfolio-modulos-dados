"""Gera README de cada modulo, README da raiz, o site (docs/) e os textos do LinkedIn (linkedin/).

TODO numero publicado vem dos arquivos modulos/*/resultados/metricas.json: se a medicao mudar, rode
`python rodar_tudo.py` e depois `python gerar_documentacao.py` e os textos acompanham.

Uso:  python gerar_documentacao.py
"""
from __future__ import annotations

import datetime
import hashlib
import html
import json
import re
import shutil
from pathlib import Path

from comum.fluxos import PAGINAS, fluxo, icone

RAIZ = Path(__file__).resolve().parent
AVISO = "Todos os dados deste repositório são **sintéticos** (gerados com semente fixa). Nada aqui representa empresa, cliente, fornecedor ou pessoa real."


# Materiais seguros (nao aparecem no site, README raiz nem textos do LinkedIn). Esvazie para voltar a publicar.
SEGURADOS = set()
HOLD_FLUXO = True  # modulo antigo de fluxo de caixa e pagina interativa removidos do repositorio
OCULTOS = set()

URL_SITE = "https://danielporteirinha-design.github.io/portfolio-modulos-dados/"


def pct(v: float, casas: int = 1) -> str:
    return f"{v * 100:.{casas}f}".replace(".", ",") + "%"


def brl(v: float) -> str:
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def carregar(nome: str) -> dict:
    return json.loads((RAIZ / "modulos" / nome / "resultados" / "metricas.json").read_text(encoding="utf-8"))


def montar() -> list[dict]:
    n, c, k = (carregar(x) for x in ("nota_fiscal", "custo_preco", "cameras"))
    nr = n["regra_de_empate"]
    sem, com = nr["sem_a_regra"], nr["com_a_regra"]
    pol = c["politicas"]
    A, B1, B2 = (pol["A_revisao_manual_trimestral"], pol["B1_proposta_por_nota_age_abaixo_do_minimo"], pol["B2_proposta_por_nota_age_abaixo_da_meta"])
    an, fl, vf = k["anonimizacao"], k["fila"], k["verificacao_por_foto"]
    cob = an["cobertura_margem_20pct"]

    return [
        {
            "pasta": "nota_fiscal", "numero": 2, "titulo": "Leitura de nota fiscal: pareamento de itens com o cadastro",
            "resumo": "Casa cada item da nota com o produto do cadastro, aprende o que o operador confirma e se recusa a chutar quando há dúvida.",
            "problema": "Digitar nota fiscal item a item é lento e gera erro. O difícil não é ler o texto: é saber que “REFR 350ML LATA” e “CC SEM AÇÚCAR 200ML VD” são produtos que já existem no cadastro, e quantas unidades vêm na caixa.",
            "faz": [
                "Normaliza a descrição da nota (sem acento, abreviaturas do comércio), extrai tamanho, embalagem e fator de caixa (C/12, 6X) e pontua cada produto do cadastro.",
                "Lembra a ligação por fornecedor: a próxima nota do mesmo fornecedor já chega ligada.",
                "**Empate no topo não pré-preenche:** quando dois candidatos têm a mesma pontuação, o operador escolhe entre as opções.",
                "Contrato e proteções da camada de IA (`camada_ia.py`), usada quando o pareamento determinístico não basta.",
                "**Acompanha e historia o trabalho da IA** (`historico_ia.py`): cada sugestão e cada decisão humana viram um evento num registro só de acréscimo, encadeado por hash, com painel mensal de taxa de correção e alerta.",
                "**Quadros para vídeo** (`quadros/`): 16 quadros 1920×1080 com dados fictícios e tarjas, mais `roteiro_quadros.md` com duração, texto na tela e narração.",
            ],
            "regras": [
                "**Preço e custo nunca vêm da IA:** o pedido ao modelo não contém valores e qualquer campo monetário na resposta é descartado.",
                "A IA só pode escolher produtos do catálogo enviado; id fora do catálogo é descartado.",
                "Dúvida nunca vira palpite: confiança abaixo do limite vira “sem sugestão”. Resposta inválida nunca derruba a tela.",
                "Se a IA falhar ou não estiver configurada, o pareamento determinístico assume (a tela nunca fica pior).",
                "A decisão final é sempre do operador.",
            ],
            "medicao": n["como_medir"],
            "resultados": [
                ("Notas, itens e itens novos (não existem no cadastro)", f"{n['notas']} notas, {n['itens']:,} itens, {n['itens_novos_cadastro']} novos".replace(",", ".")),
                ("Pareamento puro (sem memória): acerto do 1º candidato / está entre os 3 primeiros", f"{pct(n['pareamento_sem_memoria']['top1'])} / {pct(n['pareamento_sem_memoria']['top3'])}"),
                ("Sugestões exibidas: precisão", f"{pct(com['sugestoes_exibidas']['precisao'])} (antes da regra de empate: {pct(sem['sugestoes_exibidas']['precisao'])})"),
                ("Itens que chegam pré-preenchidos", f"{pct(com['sugestoes_exibidas']['cobertura'])} (antes da regra: {pct(sem['sugestoes_exibidas']['cobertura'])})"),
                ("Sugestões erradas na tela (1ª → 2ª metade das notas)", f"{pct(com['pre_preenchidos']['sugestoes_erradas_primeira_metade'])} → {pct(com['pre_preenchidos']['sugestoes_erradas_segunda_metade'])} (antes: {pct(sem['pre_preenchidos']['sugestoes_erradas_primeira_metade'])} → {pct(sem['pre_preenchidos']['sugestoes_erradas_segunda_metade'])})"),
                ("Itens ambíguos que mostram as opções em vez de chutar", pct(com["sugestoes_exibidas"]["ambigua_mostra_opcoes"])),
                ("Itens novos que não receberam sugestão errada (1ª aparição)", f"{pct(n['itens_novos_primeira_aparicao']['sem_sugestao_errada'], 0)} de {n['itens_novos_primeira_aparicao']['quantidade']}"),
                ("Fator de caixa extraído corretamente (quando a descrição traz a dica)", f"{pct(n['fator_de_caixa']['extracao_correta'], 0)} de {n['fator_de_caixa']['com_dica_na_descricao']} itens ({n['fator_de_caixa']['itens_com_caixa_ou_fardo']} vêm em caixa ou fardo)"),
            ],
            "destaques": [(pct(com["sugestoes_exibidas"]["precisao"]), "precisão das sugestões exibidas"), (pct(n["pareamento_sem_memoria"]["top3"], 0), "dos itens têm o produto certo entre as 3 opções"), ("0", "preços ou custos vindos da IA")],
            "imagens": [
                ("tela_conferencia_da_nota.png", "Tela de conferência de uma nota com a origem de cada sugestão", "Uso: cada linha mostra de onde veio a sugestão (memória, pareamento, empate ou sem sugestão)."),
                ("curva_de_aprendizado.png", "Curva de aprendizado do pareamento ao longo das notas", "Medição: evolução dos itens pré-preenchidos corretamente ao longo das 120 notas."),
                ("distribuicao_pontuacao.png", "Distribuição da pontuação do pareamento para itens certos, errados e novos", "Medição: separação entre acertos, erros e itens novos pela pontuação."),
                ("registro_encadeado.png", "Trecho do registro de decisões com a única correção do período em destaque", "Acompanhamento: cada linha guarda o hash da anterior; a memória do fornecedor errou uma vez e o operador corrigiu."),
                ("painel_mensal_da_ia.png", "Taxa de correção mensal das sugestões com limite de alerta de 3%", "Acompanhamento: taxa de correção por mês, com a contagem de decisões do operador."),
            ],
            "limitacoes": [
                "**O acompanhamento é simulado:** as decisões do operador são geradas pela simulação (confirma o certo, corrige o errado). O painel nunca disparou alerta; o disparo é coberto por teste, não por dado. O hash torna a adulteração detectável, mas não é assinatura digital nem prova jurídica.",
                "**A primeira medição revelou uma falha:** a pontuação saturava em 1,00 e as 40 sugestões erradas (de 876) eram todas empates no topo. A regra de empate foi criada a partir disso: a precisão subiu de "
                f"{pct(sem['sugestoes_exibidas']['precisao'])} para {pct(com['sugestoes_exibidas']['precisao'])}, e o custo foi ter menos itens pré-preenchidos ({pct(sem['sugestoes_exibidas']['cobertura'])} → {pct(com['sugestoes_exibidas']['cobertura'])}).",
                "A regra de empate é uma regra de princípio (sem parâmetro ajustado), mas foi descoberta e avaliada nos mesmos dados sintéticos; com notas reais os números serão diferentes.",
                "O operador simulado sempre confirma o item certo; operadores reais erram e se cansam. As descrições são geradas por regras de abreviação, mais regulares que notas reais.",
                "**Este repositório não lê a foto da nota.** Ele parte do texto já extraído e demonstra o pareamento e o contrato da camada de IA (que aqui não chama nenhum modelo).",
                "Atualização de custo e preço de venda: ver o módulo 3.",
            ],
            "stack": "Python, pandas, Matplotlib, pytest",
        },
        {
            "pasta": "custo_preco", "numero": 3, "titulo": "Custo e preço de venda a partir da nota",
            "resumo": "Calcula o custo unitário de cada item da nota, mede a margem e propõe o preço de venda, sem gravar nada sem confirmação e sem aceitar custo suspeito.",
            "problema": "O custo dos fornecedores muda toda semana. Se o preço de venda não acompanha, a margem some sem ninguém perceber, e um erro de embalagem na nota (caixa com 12 lançada como unidade) pode virar um preço absurdo.",
            "faz": [
                "Custo unitário = preço da embalagem ÷ unidades por embalagem, em `Decimal` (sem erro de ponto flutuante).",
                "Preço sugerido pela margem-alvo da categoria, descontando impostos e taxa média de cartão, com arredondamento comercial para cima (…,90).",
                "Classifica cada item: manter, acompanhar, reajustar ou **revisar custo**.",
                "Simula 52 semanas com choques de fornecedor para comparar políticas de reprecificação.",
            ],
            "regras": [
                "**Custo atípico não vira reajuste:** variação acima de 40% manda revisar a nota e a tela não exibe margem nem preço sugerido absurdos.",
                "O preço é uma proposta; quem grava é o operador.",
                "O custo vem da nota, nunca de IA.",
                "Entrada inválida (preço zero, embalagem 0, margem mínima maior que a meta) gera erro em português, pronto para a tela.",
            ],
            "medicao": c["como_medir"],
            "resultados": [
                ("Margem média em 52 semanas", f"A (revisão trimestral): {pct(A['margem_media'])} · B1: {pct(B1['margem_media'])} · B2: {pct(B2['margem_media'])} (meta {pct(c['meta_media_ponderada'])})"),
                ("Produtos abaixo da margem mínima (média das semanas)", f"A: {pct(A['produtos_abaixo_da_minima_media'])} · B1: {pct(B1['produtos_abaixo_da_minima_media'])} · B2: {pct(B2['produtos_abaixo_da_minima_media'])}"),
                ("Receita não capturada contra o preço-meta no ano", f"A: {brl(A['receita_nao_capturada_brl_ano'])} · B1: {brl(B1['receita_nao_capturada_brl_ano'])} · B2: {brl(B2['receita_nao_capturada_brl_ano'])}"),
                ("Alterações de preço no ano", f"A: {A['alteracoes_de_preco']} · B1: {B1['alteracoes_de_preco']} · B2: {B2['alteracoes_de_preco']}"),
                ("Erros de embalagem injetados e barrados pela regra", f"{c['erros_de_embalagem']['detectados_pela_regra']} de {c['erros_de_embalagem']['injetados']}"),
            ],
            "destaques": [(f"{c['erros_de_embalagem']['detectados_pela_regra']}/{c['erros_de_embalagem']['injetados']}", "erros de embalagem barrados antes de virar preço"), (pct(B2["margem_media"]), f"margem média da política B2 (meta {pct(c['meta_media_ponderada'])})"), (pct(A["margem_media"]), "margem média da revisão trimestral (A)")],
            "imagens": [
                ("tela_proposta_de_preco.png", "Tela de proposta de custo e preço com status por item", "Uso: proposta por item; o custo atípico mostra “Revisar custo” e esconde margem e preço sugerido."),
                ("margem_semanal_politicas.png", "Margem semanal em três políticas de reprecificação", "Medição: margem e produtos abaixo do mínimo em 52 semanas, com três choques de fornecedor."),
                ("protecao_erro_de_embalagem.png", "Distribuição da variação de custo com o limite de 40%", "Medição: a regra separa notas corretas de notas com erro de embalagem."),
            ],
            "limitacoes": [
                "**Resultado desfavorável publicado:** a política B1 (proposta por nota, age só abaixo da margem mínima) teve margem menor que a revisão trimestral manual (A). Esse foi o resultado da primeira simulação. B2 foi acrescentada depois, para separar o efeito do gatilho do efeito da frequência. As três estão publicadas.",
                f"Mesmo com B2, a revisão trimestral (A) manteve margem ligeiramente maior ({pct(A['margem_media'])} contra {pct(B2['margem_media'])}) neste cenário. **O único benefício medido não é margem:** é a barreira contra erro de nota ({c['erros_de_embalagem']['detectados_pela_regra']} de {c['erros_de_embalagem']['injetados']} erros injetados). Que a proposta por nota reduza o trabalho de revisão é uma hipótese que esta simulação não mede.",
                "A política A é favorecida de propósito: conhece o custo real de todos os itens no dia da revisão, o que na prática exigiria reler todas as notas do trimestre.",
                "O resultado depende das premissas de comportamento (listadas em `resultados/metricas.json`); com dados reais o comportamento do operador e dos fornecedores será outro.",
                "Os erros injetados são todos de ×12 (caixa lançada como unidade). A regra dos 40% só pega erro que mova o custo mais que isso; um erro menor passa, e um aumento real acima de 40% é tratado como suspeito e exige conferência.",
                "Margem de contribuição simplificada: não considera perdas, frete nem prazo de pagamento.",
            ],
            "stack": "Python, `Decimal`, pandas, NumPy, Matplotlib, pytest",
        },
        {
            "nota": "Sem reconhecimento facial: nenhuma função do módulo identifica quem é a pessoa.",
            "pasta": "cameras", "numero": 4, "titulo": "IA em câmeras: anti-furto e anti-erro no caixa, com decisão humana",
            "capa": ("img/cards/card_cameras.webp", "A câmera avisa, você confere: câmera, indício, aviso no celular e conferência", "Uso: a câmera observa o caixa e a gaveta, a IA marca um indício, o gestor recebe o aviso no celular e decide."),
            "resumo": "IA sobre as câmeras do caixa que marca possíveis erros e furtos na gaveta e avisa o gestor no celular, para ele conferir as imagens e decidir. A IA só indica; este módulo publica a parte medida com dados sintéticos: anonimização e verificação com três estados.",
            "problema": "Erro de troco, gaveta aberta fora de hora e diferença de caixa passam despercebidos no meio da correria, e ninguém assiste a todas as câmeras o dia inteiro. O gestor só descobria no fechamento. Câmeras também geram imagem de clientes e de funcionários, então o desenho precisa de privacidade e de revisão humana.",
            "faz": [
                "**Indício (uso no sistema real, descrito aqui e não medido):** a IA marca um possível erro ou furto no caixa e na gaveta. Ela não acusa ninguém: só marca o momento.",
                "**Aviso (uso no sistema real, descrito aqui e não medido):** uma notificação push chega ao celular do gestor, que confere as imagens e decide.",
                "**Privacidade (medida aqui):** pixeliza em grade toda pessoa detectada, com margem de segurança, antes de o quadro sair do computador local.",
                "**Verificação por foto (medida aqui):** contrato com três estados (feito, não feito, não deu para ver) e proteções para a resposta de um modelo.",
            ],
            "regras": [
                "**Não existe reconhecimento facial neste repositório.** Nenhuma função identifica quem é a pessoa.",
                "A IA só indica: é indício para revisão humana, nunca prova, e nunca aplica penalidade sozinha.",
                "Dúvida vira “não deu para ver”; “não feito” nunca é tratado como certeza.",
                "Resposta inválida do modelo nunca quebra o fluxo.",
                "Nenhuma imagem de pessoa real é usada neste repositório: as cenas são silhuetas abstratas geradas por código.",
            ],
            "medicao": "Anonimização: pixels de pessoa (gabarito) cobertos / pixels de pessoa. Verificação por foto: cobertura x erro ao variar o limite de confiança. O aviso no celular e a detecção de erro ou furto não são medidos aqui.",
            "resultados": [
                ("Pixels de pessoa anonimizados, margem de 20% e erro de posição de 6%", f"detector que acerta 90%: {pct(cob['recall_90%'])} · 95%: {pct(cob['recall_95%'])} · 99%: {pct(cob['recall_99%'])}"),
                ("Detalhe fino restante nas caixas / quadro fora delas", f"{pct(an['verificacao_cena_exemplo']['detalhe_fino_restante_nas_caixas'], 0)} do original / {'idêntico' if an['verificacao_cena_exemplo']['fora_das_caixas_identico'] else 'alterado'}"),
                (f"Verificação por foto, limite {vf['limite']:.2f} (modelo hipotético)".replace(".", ","), f"decide {pct(vf['cobertura'], 0)} das fotos e erra {pct(vf['erro_entre_decididas'])} das decididas (sem limite: {pct(vf['erro_sem_limite'])})"),
            ],
            "destaques": [(pct(cob["recall_95%"], 0), "dos pixels de pessoa cobertos com detector de 95% de acerto"), ("3", "estados na verificação: feito, não feito, não deu para ver"), ("0", "imagens de pessoas reais e rostos identificados")],
            "imagens": [
                ("anonimizacao_antes_depois.png", "Quadro original, anonimizado e anonimizado com uma pessoa não detectada", "Uso: a mesma cena original, anonimizada e com uma pessoa não detectada (falso negativo)."),
                ("cobertura_anonimizacao.png", "Cobertura de pixels de pessoa por margem e por acerto do detector", "Medição: cobertura de pixels de pessoa em função da margem e do acerto do detector."),
                ("limite_de_confianca.png", "Troca entre fotos decididas e erro ao variar o limite de confiança", "Medição: como o limite de confiança troca cobertura por erro (modelo hipotético)."),
            ],
            "limitacoes": [
                "**O aviso no celular e a detecção de erro ou furto não foram medidos aqui.** Descrevem o uso no sistema real. Este repositório mede só a anonimização e a verificação com três estados.",
                "**O detector é simulado.** A demonstração mede a anonimização dado um detector imperfeito, não mede um modelo de visão computacional. Em produção, o detector é um modelo pronto de detecção de objetos rodando no computador local.",
                f"**A margem não resolve pessoa não detectada:** com um detector de 90% de acerto, só {pct(cob['recall_90%'], 0)} dos pixels de pessoa ficam cobertos, mesmo com margem de 20%. Por isso a retenção de imagens deve ser curta e o acesso restrito, independentemente da anonimização.",
                "A anonimização remove o detalhe fino (rosto, traços), mas o formato grosseiro da silhueta, na escala do bloco, continua visível.",
                "A curva do limite de confiança usa um modelo hipotético (acerto bruto de 85%). Ela mostra o raciocínio para escolher o limite, não o desempenho de um modelo real.",
                "**Uso real exige avaliação jurídica** (LGPD: finalidade, base legal, aviso de monitoramento, retenção, regras para funcionários). Este repositório não é aconselhamento jurídico.",
            ],
            "stack": "Python, Pillow, NumPy, pandas, Matplotlib, pytest",
        },
    ]


def readme_modulo(m: dict) -> str:
    L = [f"# Módulo {m['numero']}: {m['titulo']}", "", f"> {AVISO}", "", m["resumo"], "", "## Problema", "", m["problema"], "", "## O que o módulo faz", ""]
    L += [f"- {x}" for x in m["faz"]]
    L += ["", "## Regras de projeto", ""] + [f"- {x}" for x in m["regras"]]
    L += ["", "## Como é medido", "", m["medicao"], "", "## Resultado (dados sintéticos)", "", "| Medida | Valor |", "|---|---|"]
    L += [f"| {a} | {b} |" for a, b in m["resultados"]]
    L += ["", "Os números acima vêm de `resultados/metricas.json`, regenerado a cada execução.", "", "## Imagens", ""]
    for arq, alt, leg in m["imagens"]:
        L += [f"![{alt}](imagens/{arq})", f"*{leg}*", ""]
    L += ["## Limitações e o que falta", ""] + [f"- {x}" for x in m["limitacoes"]]
    L += ["", "## Stack", "", m["stack"], "", "## Como rodar", "", "```bash", "pip install -r ../../requisitos.txt", "python executar.py            # gera dados, métricas e imagens", "python -m pytest -q testar.py  # testes", "```", ""]
    return "\n".join(L)


def readme_raiz(ms: list[dict]) -> str:
    L = ["# Portfólio de módulos: dados, automação e IA com controle humano", "",
         f"> {AVISO}", "",
         f"{len(ms)} módulos independentes, extraídos de problemas reais de gestão de varejo alimentício e **reconstruídos do zero com dados sintéticos**, cada um com testes, medição do resultado e uma seção de limitações. Este repositório não contém o sistema de gestão completo, nem dados, clientes ou fornecedores reais.", "",
         "## Módulos", "", "| # | Módulo | Resultado medido (dados sintéticos) |", "|---|---|---|"]
    for m in ms:
        top = "; ".join(f"**{v}** {t}" for v, t in m["destaques"][:2])
        L.append(f"| {m['numero']} | [{m['titulo']}](modulos/{m['pasta']}/README.md) | {top} |")
    L += ["", "## Princípios que valem para todos os módulos", "",
          "- **A IA sugere, a pessoa decide.** Preço e custo nunca vêm da IA; dúvida nunca vira palpite; resposta inválida nunca derruba a tela.",
          "- **Medir antes de afirmar.** Cada módulo diz como o resultado é medido e publica também o que deu errado (veja a seção “Limitações” de cada README).",
          "- **Privacidade por padrão.** Sem dados reais, sem reconhecimento facial, anonimização local, contagens em vez de imagens.",
          "- **Erro claro em vez de número inventado.** Entrada inválida gera mensagem em português.", "",
          "## Como rodar tudo", "", "```bash", "pip install -r requisitos.txt", "python rodar_tudo.py            # testes e regeneração de métricas e imagens", "python gerar_documentacao.py   # atualiza READMEs, site e textos a partir das métricas", "```", "",
          "## Estrutura", "", "```", "modulos/<modulo>/   código, dados sintéticos, resultados, imagens e testes", "comum/              estilo visual compartilhado, identidade_visual.md e telas_do_sistema.md", "docs/               site estático (GitHub Pages), página interativa e telas do sistema", "linkedin/           textos prontos de projetos e posts", "video/              roteiro e prompt do vídeo institucional", "```", "",
          "## O que este repositório não é", "", "- Não é o sistema de gestão completo.", "- Não usa dados, imagens ou documentos reais.", "- Não identifica pessoas por rosto.", "- Não é aconselhamento fiscal, contábil ou jurídico: tributos e uso de câmeras devem ser validados com o contador e com um advogado.", ""]
    return "\n".join(L)


def site(ms: list[dict]) -> str:
    e = html.escape
    secoes, indice = [], []
    for m in ms:
        cards = "".join(f'<div class="num"><strong>{e(v).replace(" ", "&nbsp;")}</strong><span>{e(t)}</span></div>' for v, t in m["destaques"])
        figs_l = [
            f'<figure><div class="rolagem"><a class="zoom" href="img/{m["pasta"]}__{a}" aria-label="Abrir imagem em tamanho real: {e(alt)}">'
            f'<img src="img/{m["pasta"]}__{a}" alt="{e(alt)}" loading="lazy"></a></div><figcaption>{e(leg)} <em>No celular: deslize para o lado ou toque para abrir em tamanho real.</em></figcaption></figure>'
            for a, alt, leg in m["imagens"]]
        if m.get("capa"):
            cp, calt, cleg = m["capa"]
            fig_topo = f'<figure><img src="{cp}" alt="{e(calt)}" width="1080" height="1350" loading="lazy" style="max-width:420px;margin:0 auto"><figcaption>{e(cleg)}</figcaption></figure>'
            figuras = "".join(figs_l)
        else:
            figuras = "".join(figs_l[1:])
            fig_topo = figs_l[0] if figs_l else ""
        lead = m["resumo"].split(". ")[0].rstrip(".") + "."
        nota_html = f'<p class="selo-nota">{e(m["nota"])}</p>' if m.get("nota") else ""
        linhas = "".join(f"<tr><th scope='row'>{e(a)}</th><td>{e(b)}</td></tr>" for a, b in m["resultados"])
        lim = "".join(f"<li>{_md(x)}</li>" for x in m["limitacoes"])
        regras = "".join(f"<li>{_md(x)}</li>" for x in m["regras"])
        curto = m["titulo"].split(":")[0].split(" com ")[0]
        v0, t0 = m["destaques"][0]
        indice.append(f'<li><a href="#{m["pasta"]}"><span class="n">{m["numero"]}</span><span class="it"><strong>{e(curto)}</strong><small>{e(v0)} · {e(t0)}</small></span></a></li>')
        secoes.append(f"""<section id="{m['pasta']}">
<h2><span class="n">{m['numero']}</span><span>{e(m['titulo'])}</span></h2>
<p class="lead">{e(lead)}</p>
{nota_html}
<div class="figs">{fig_topo}</div>
<div class="nums">{cards}</div>
<details class="mais"><summary>Ver problema, regras, medição e limitações</summary>
<h3>Problema</h3><p>{e(m['problema'])}</p>
<h3>Regras de projeto</h3><ul>{regras}</ul>
<div class="figs">{figuras}</div>
<h3>Como é medido</h3><p>{e(m['medicao'])}</p>
<table><caption>Resultado (dados sintéticos)</caption><tbody>{linhas}</tbody></table>
<h3>Limitações e o que deu errado</h3><ul>{lim}</ul>
<p class="stack"><strong>Stack:</strong> {e(m['stack'])}</p>
</details>
</section>""")
    hoje = datetime.date.today().strftime("%d/%m/%Y")
    foto_tag = '<img src="img/perfil.webp" alt="">' if (RAIZ / "docs" / "img" / "perfil.webp").exists() else ""
    def parte(nome, rotulo, texto, classe="bloco"):
        return (f'<span class="{classe}"><i class="ico">{icone(nome)}</i>'
                f'<span class="txt"><small>{rotulo}</small>{texto}</span></span>')

    def cartao(href, titulo, desafio, solucao, valor, legenda, ressalva):
        return (f'<a class="cartao-t" href="{href}"><strong class="tit">{titulo}</strong><span class="brief">'
                + parte("alerta", "O desafio", desafio) + parte("ideia", "A solução", solucao)
                + parte("linhas", "O resultado", f"<b>{valor}</b>{legenda}<em>{ressalva}</em>", "bloco res")
                + '</span><span class="ver">Confira <span aria-hidden="true">→</span></span></a>')
    cartoes_carrossel = "".join(cartao(*c) for c in (
        ("leitura_documentos.html", "Notas fiscais lançadas com IA",
         "Nota digitada à mão, com erro, atraso e preço desatualizado.",
         "Foto ou PDF vira lançamento. A IA sugere o produto e o preço, e a pessoa confere antes de salvar.",
         "86,6%", "dos itens já chegam com sugestão, com 99,9% de acerto.", "Notas sintéticas; tempo não cronometrado."),
        ("fluxo_caixa_caso.html", "Previsão de fluxo de caixa",
         "A planilha não mostrava com antecedência o dia crítico.",
         "Saldo projetado dia a dia, em três cenários, com sugestão de remanejamento para o gestor decidir.",
         "12 semanas", "de saldo projetado à frente, no máximo ajustável.", "Valores de demonstração."),
        ("cardapio_digital.html", "Pedidos com IA e Pix automático",
         "Pedido anotado à mão e comprovante de Pix para conferir.",
         "Cardápio com IA e Pix confirmado pelo banco. O pedido entra sozinho na cozinha.",
         "Zero", "comprovantes para conferir: o banco confirma o Pix.", "Tempo não medido."),
        ("cameras_caso.html", "Alerta de perdas no caixa com IA",
         "Erro ou desvio no caixa só aparecia no fechamento.",
         "A IA marca o indício e avisa o gestor, que confere as imagens e decide.",
         "91–99%", "dos pixels de pessoas cobertos na privacidade.", "Dados sintéticos; detecção não medida."),
        ("escala_equipe.html", "Escala de equipe automática",
         "Escala manual, demorada, com as mesmas pessoas nos piores dias.",
         "Cálculo que monta o ano e divide turnos, folgas e feriados. Cada funcionário consulta o seu.",
         "100%", "das manhãs cobertas e ninguém com mais de 6 dias seguidos.", "Equipe fictícia.")))
    nav = "".join(f'<a href="#{m["pasta"]}">{m["numero"]}. {e(m["titulo"].split(":")[0].split(" com ")[0])}</a>' for m in ms)
    tecnico = f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Detalhes técnicos: medições e limitações</title><link rel="stylesheet" href="css/site.css"></head><body>
<header><p><a href="index.html">← Todas as soluções</a></p><h1>Detalhes técnicos</h1><p class="sub">Módulos com dados fictícios, medição e limitações.</p></header>
<nav aria-label="Módulos">{nav}{"" if HOLD_FLUXO else '<a class="destaque" href="interativo.html">Experimente</a>'}</nav>
<main id="conteudo">
<section class="intro"><p>Toque em um trabalho acima, ou veja abaixo os módulos com dados fictícios e medição.</p>
</section>
{''.join(secoes)}
</main>
</body></html>"""
    (RAIZ / "docs" / "tecnico.html").write_text(tecnico, encoding="utf-8")
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Portfólio de módulos: dados, automação e IA com controle humano</title>
<meta name="description" content="Módulos de dados e automação para varejo, com dados sintéticos, medição de resultado e limitações publicadas.">
<meta name="theme-color" content="#FFFFFF"><meta name="color-scheme" content="light">
<link rel="manifest" href="manifest.webmanifest"><link rel="icon" href="img/icone_192.png"><link rel="apple-touch-icon" href="img/icone_180.png">
<link rel="stylesheet" href="css/site.css"></head><body class="inicio">
<a class="pular" href="#conteudo">Ir para o conteúdo</a>
<div class="tela-inicial">
<header><a class="quem-sou" href="sobre.html" aria-label="Sobre Daniel Sarmento: abrir perfil profissional"><span class="avatar" aria-hidden="true"><svg viewBox="0 0 24 24" width="48" height="48" fill="currentColor"><circle cx="12" cy="8" r="4.2"/><path d="M3.5 21c.6-4.6 4.1-7 8.5-7s7.9 2.4 8.5 7z"/></svg>{foto_tag}</span><span class="nome"><strong>Daniel Sarmento</strong><small>Sobre mim <span aria-hidden="true">→</span></small></span></a><h1>Dados, automação e IA com controle humano</h1><p class="sub">Analista de dados. Graduando em Ciência de Dados.</p><p class="sub">Mais de 50 soluções de software criadas para empresas e instituições. Aqui, 5 projetos com foco em dados e IA.</p>
<p class="atualizado">Última atualização: {hoje}</p>
<p class="aviso">Dados 100% fictícios.</p></header>
<section class="trabalhos" id="conteudo" aria-labelledby="t-trab"><h2 id="t-trab"><span>Design responsivo</span></h2><p class="perso">Adaptado a qualquer plataforma. Soluções personalizáveis para a sua empresa.</p>
<div class="carrossel" id="carrossel" data-carrossel role="region" aria-roledescription="carrossel" aria-label="Trabalhos realizados">
<div class="trilho" id="trilho" tabindex="0">{cartoes_carrossel}</div>
<div class="ctrl"><button type="button" data-ant aria-label="Trabalho anterior">←</button><span data-conta></span><button type="button" data-prox aria-label="Próximo trabalho">→</button></div></div></section>
</div>
<footer><p class="atualizado">Última atualização: {hoje}</p><p>Daniel Sarmento · <a href="https://www.linkedin.com/in/daniel-sarmento-4a50b0169">LinkedIn</a></p>
<p><a href="tecnico.html">Detalhes técnicos: código, medições e limitações</a></p>
<p>Uso de tributos e de câmeras em produção exige validação com contador e com advogado de proteção de dados.</p></footer><script src="js/carrossel.js"></script></body></html>"""


def _md(t: str) -> str:
    """Converte **negrito** e `codigo` simples em HTML (o resto e escapado)."""
    partes, out, negrito, codigo = html.escape(t), "", False, False
    i = 0
    while i < len(partes):
        if partes.startswith("**", i):
            out += "</strong>" if negrito else "<strong>"
            negrito = not negrito
            i += 2
        elif partes[i] == "`":
            out += "</code>" if codigo else "<code>"
            codigo = not codigo
            i += 1
        else:
            out += partes[i]
            i += 1
    return out + ("</strong>" if negrito else "") + ("</code>" if codigo else "")


CSS = """/* Portfolio: visual executivo, claro e discreto, desenhado para celular (coluna unica, tambem no computador). Ver comum/identidade_visual.md. */
:root{--bg:#E9EEF3;--soft:#F8FAFC;--card:#E8EFF3;--surface:#fff;--border:#CBD5E1;--text:#1E293B;--muted:#64748B;--brand:#4F7C82;--brand-dark:#3C6167;--brand-soft:#DDEBEE;--ink:#334155;--dourado-forte:#B7791F;--col:680px}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:64px;-webkit-text-size-adjust:100%}
body{margin:0;font:16px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,Helvetica,Arial,sans-serif;color:var(--text);background:var(--bg);-webkit-font-smoothing:antialiased}
.pular{position:absolute;left:-999px}.pular:focus{left:8px;top:8px;background:#fff;padding:.6rem 1rem;border-radius:8px;z-index:20}
header{max-width:var(--col);margin:0 auto;padding:calc(2rem + env(safe-area-inset-top)) 1.25rem 1.2rem}
header h1{margin:0 0 .5rem;font-size:1.75rem;line-height:1.2;letter-spacing:-.02em;font-weight:650}
.sub{margin:0;color:var(--muted);font-size:1rem;line-height:1.5}
.aviso{margin:1rem 0 0;padding:.6rem .8rem;background:var(--card);border-radius:10px;color:var(--muted);font-size:.82rem;line-height:1.45}
.eyebrow{margin:0 0 .6rem;font-size:.75rem;font-weight:600;letter-spacing:.1em;text-transform:uppercase;color:var(--brand)}
nav{position:sticky;top:0;z-index:10;background:rgba(255,255,255,.92);backdrop-filter:saturate(1.4) blur(10px);-webkit-backdrop-filter:saturate(1.4) blur(10px);border-bottom:1px solid var(--border);display:flex;gap:.25rem;overflow-x:auto;padding:.35rem max(1rem,calc((100% - var(--col))/2 + .75rem));scrollbar-width:none;-webkit-overflow-scrolling:touch}
nav::-webkit-scrollbar{display:none}
nav a{flex:none;min-height:44px;display:inline-flex;align-items:center;padding:0 .8rem;border-radius:8px;color:var(--muted);font-weight:500;font-size:.86rem;text-decoration:none;white-space:nowrap}
nav a:hover,nav a:focus-visible{color:var(--text);background:var(--card)}
nav a.destaque{background:var(--brand-soft);color:var(--brand-dark);font-weight:600;margin-left:auto}
main{max-width:var(--col);margin:0 auto;padding:0 1.25rem 2.5rem}
section{padding:0;margin-top:1.4rem;background:none}
main>section{background:var(--surface);border:1px solid var(--border);border-radius:18px;padding:1.2rem;box-shadow:0 1px 2px rgba(15,23,42,.03)}
main>.intro{background:none;border:0;box-shadow:none;padding:.2rem 0;color:var(--muted)}
.atualizado{margin:.5rem 0 0;color:var(--muted);font-size:.82rem}.destaque-caso{padding-bottom:.4rem}.destaque-caso p{color:var(--ink)}.chamada{margin:1rem 0 0}.chamada a{display:flex;align-items:center;justify-content:space-between;gap:1rem;min-height:56px;padding:.9rem 1.1rem;border-radius:14px;background:var(--brand-soft);color:var(--brand-dark);text-decoration:none;line-height:1.4;font-size:.92rem;border:1px solid #DCE8EA}
.chamada a strong{color:var(--text);font-weight:600}
h2{margin:0 0 .5rem;display:flex;flex-direction:column;gap:.3rem;font-size:1.25rem;line-height:1.3;letter-spacing:-.01em;font-weight:650}
.n,.rot{background:none;color:var(--brand);font-size:.72rem;font-weight:600;letter-spacing:.1em;width:auto;height:auto;display:block;border-radius:0}
.n::before{content:"MÓDULO "}
h3{margin:1.6rem 0 .4rem;font-size:.72rem;text-transform:uppercase;letter-spacing:.09em;color:var(--muted);font-weight:600}
.lead{font-size:.97rem;color:var(--muted);margin-top:0}
.nums{display:grid;grid-template-columns:1fr 1fr;gap:.6rem;margin:1.1rem 0}
.num{background:var(--card);border-radius:14px;padding:.8rem .9rem}
.num strong{display:block;font-size:1.35rem;line-height:1.1;color:var(--text);letter-spacing:-.02em;font-weight:650;font-variant-numeric:tabular-nums}.num span{color:var(--muted);font-size:.78rem;line-height:1.35;display:block;margin-top:.35rem}
.num:last-child:nth-child(odd){grid-column:1/-1}
.mais{margin-top:1rem;border-top:1px solid var(--border);padding-top:.2rem}
.mais>summary{cursor:pointer;font-weight:600;color:var(--brand-dark);min-height:52px;display:flex;align-items:center;justify-content:space-between;font-size:.92rem;list-style:none}
.mais>summary::-webkit-details-marker{display:none}
.mais>summary::after{content:"+";font-size:1.3rem;font-weight:400;color:var(--muted)}.mais[open]>summary::after{content:"−"}
ul{padding-left:1.1rem}li{margin:.35rem 0}li::marker{color:var(--brand)}
.figs{display:grid;grid-template-columns:1fr;gap:1.2rem;margin:1.2rem 0}figure{margin:0;min-width:0}
.rolagem{overflow-x:auto;-webkit-overflow-scrolling:touch;border-radius:12px}.rolagem img{min-width:640px}.zoom{display:block;cursor:zoom-in}figure img{display:block;width:100%;height:auto;border:1px solid var(--border);border-radius:12px;background:#fff}
figcaption{font-size:.82rem;color:var(--muted);margin-top:.5rem;line-height:1.45}figcaption em{display:block;font-size:.74rem;opacity:.85}
table{width:100%;border-collapse:collapse;margin:1.2rem 0;font-size:.93rem}caption{text-align:left;font-weight:600;padding:.3rem 0;font-size:.72rem;text-transform:uppercase;letter-spacing:.09em;color:var(--muted)}
tr{display:block;padding:.65rem 0;border-top:1px solid var(--border)}th,td{display:block;text-align:left;padding:0}
th{font-weight:400;font-size:.82rem;color:var(--muted);margin-bottom:.15rem}td{font-weight:600;font-variant-numeric:tabular-nums}
details{border:0}
summary{cursor:pointer}
code{background:var(--card);padding:.05rem .3rem;border-radius:5px;font-size:.86em;word-break:break-word}.stack{color:var(--muted);font-size:.85rem;margin-top:1.4rem}
.sobre,.trabalhos{max-width:var(--col);margin:0 auto;padding:1.4rem 1.25rem .2rem}
.sobre h2,.trabalhos h2{font-size:1.3rem}
.sobre,.trabalhos{background:#fff;border:1px solid var(--border);border-top:4px solid var(--brand);border-radius:18px;box-shadow:0 2px 10px rgba(15,23,42,.07);margin:1rem .75rem;padding:1.4rem 1.25rem 1.2rem}
@media(min-width:720px){.sobre,.trabalhos{margin:1rem auto}}
.destaque-caso{background:#FFF7E6;border-color:#E3C27A;border-top-color:var(--dourado-forte)}
.destaque-caso .rot{color:var(--dourado-forte)}
.destaque-caso .chamada a{background:#fff;border:1px solid #E3C27A}
main>section{border-top:4px solid var(--brand);box-shadow:0 2px 10px rgba(15,23,42,.07)}
.num,.perfil,.fatos li,.cartao{border:1px solid #D3DEE6}
nav{background:var(--bg)}
.fatos{list-style:none;padding:0;margin:1.1rem 0;display:grid;grid-template-columns:1fr 1fr;gap:.6rem}.fatos li{margin:0;background:var(--card);border-radius:14px;padding:.75rem .85rem;font-size:.88rem;line-height:1.35}.fatos strong{display:block;font-size:.68rem;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);margin-bottom:.25rem;font-weight:600}
.indic{display:grid;grid-template-columns:1fr 1fr;gap:.6rem;margin:1.1rem 0}.duplo{display:grid;gap:.6rem;margin:1rem 0}.perfil{background:var(--card);border-radius:14px;padding:.9rem 1rem}.perfil small{display:block;font-size:.68rem;text-transform:uppercase;letter-spacing:.09em;color:var(--brand);font-weight:600;margin-bottom:.3rem}.perfil ul{margin:0;padding-left:1.1rem;font-size:.9rem}.perfil li{margin:.3rem 0}
.links{display:flex;flex-wrap:wrap;gap:.6rem;margin:1.1rem 0 .4rem}
.btn{display:inline-flex;align-items:center;justify-content:center;min-height:48px;padding:0 1.2rem;border-radius:12px;background:var(--ink);color:#fff;text-decoration:none;font-weight:600;font-size:.92rem}
.btn.sec{background:var(--card);color:var(--text)}
.carrossel{margin:1rem 0 0}
.trilho{display:flex;gap:1rem;overflow-x:auto;scroll-snap-type:x mandatory;scroll-behavior:smooth;padding:.3rem 0 1rem;scrollbar-width:none;-webkit-overflow-scrolling:touch}.trilho::-webkit-scrollbar{display:none}
.cartao-t{flex:0 0 100%;min-width:0;scroll-snap-align:start;scroll-snap-stop:always;display:flex;flex-direction:column;border:1px solid var(--border);border-radius:18px;overflow:hidden;text-decoration:none;color:var(--text);background:#fff;box-shadow:0 2px 10px rgba(15,23,42,.05)}
.cartao-t img{width:100%;height:auto;aspect-ratio:1080/1107;object-fit:cover;object-position:bottom center;display:block;background:var(--card)}
.cx{display:flex;flex-direction:column;gap:.2rem;padding:.8rem .95rem 1rem}.cx small{font-size:.68rem;text-transform:uppercase;letter-spacing:.09em;color:var(--brand);font-weight:600}.cx strong{font-size:.98rem;line-height:1.3;font-weight:600}
.kpi{font-weight:650;font-size:1.25rem;font-variant-numeric:tabular-nums;margin-top:.4rem;letter-spacing:-.01em}.kpi em{display:block;font-style:normal;font-weight:400;color:var(--muted);font-size:.78rem;letter-spacing:0}
.ctrl{display:flex;align-items:center;justify-content:center;gap:.5rem;padding:0 1.25rem}
.ctrl button{min-height:44px;min-width:44px;border:0;background:var(--card);border-radius:12px;font:inherit;font-size:.85rem;font-weight:500;color:var(--text);cursor:pointer;padding:0 .8rem}
.pontos{display:flex;gap:.1rem}.pontos button{min-width:22px;min-height:44px;border:0;background:none;padding:0;position:relative}.pontos button::after{content:"";position:absolute;left:50%;top:50%;width:6px;height:6px;margin:-3px;border-radius:50%;background:#CBD5E1}.pontos button[aria-current="true"]::after{background:var(--brand);width:16px;border-radius:4px;margin-left:-8px}
footer{max-width:var(--col);margin:0 auto;color:var(--muted);padding:1.4rem 1.25rem calc(2.5rem + env(safe-area-inset-bottom));font-size:.82rem}footer p{margin:.3rem 0}
a{color:var(--brand-dark)}
a:focus-visible,summary:focus-visible,input:focus-visible,select:focus-visible,button:focus-visible{outline:3px solid var(--dourado-forte);outline-offset:2px}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}.trilho{scroll-behavior:auto}}
/* v2: mesmo padrao das ilustracoes (cartoes brancos arredondados, circulos numerados, pilulas, destaque dourado) */
header h1{font-size:2.15rem;line-height:1.1;font-weight:800;letter-spacing:-.03em}
.eyebrow{display:inline-block;background:#fff;border:1px solid var(--border);border-radius:999px;padding:.28rem .8rem}
.sub{font-size:1.05rem}
.aviso{background:#fff;border:1px solid var(--border);border-radius:16px}
nav{background:rgba(233,238,243,.95);gap:.4rem;border-bottom:0}
nav a{min-height:40px;margin:.35rem 0;background:#fff;border:1px solid var(--border);border-radius:999px;color:var(--text)}
nav a:hover,nav a:focus-visible{background:var(--brand-soft)}
nav a.destaque{background:var(--brand);border-color:var(--brand);color:#fff}
main>section,.sobre,.trabalhos{border:1px solid var(--border);border-top:1px solid var(--border);border-radius:24px;box-shadow:0 2px 8px rgba(15,23,42,.06)}
.trabalhos.destaque-caso{background:#FFF7E6;border:2px solid var(--dourado-forte)}
h2{font-size:1.45rem;font-weight:800;letter-spacing:-.02em}
.rot,.n{display:inline-block;width:fit-content;background:var(--brand-soft);color:var(--brand-dark);border-radius:999px;padding:.2rem .75rem;font-size:.7rem}
.destaque-caso .rot{background:#fff;color:var(--dourado-forte);border:1px solid #E3C27A}
h2:has(.n){flex-direction:row;align-items:center;gap:.8rem}
h2 .n{flex:none;display:inline-flex;align-items:center;justify-content:center;width:40px;height:40px;padding:0;border-radius:50%;background:var(--brand);color:#fff;font-size:1.1rem;font-weight:700;letter-spacing:0}
h2 .n::before{content:none}
.chamada a{background:#fff;border:1px solid var(--border);border-radius:18px;box-shadow:0 1px 3px rgba(15,23,42,.05)}
.chamada a>span:last-child{flex:none;width:36px;height:36px;border-radius:50%;background:var(--brand);color:#fff;display:inline-flex;align-items:center;justify-content:center}
.num,.perfil,.fatos li{background:#fff;border:1px solid var(--border);border-radius:18px}
.cartao-t{border-radius:24px;box-shadow:0 2px 8px rgba(15,23,42,.06)}
.cx{padding:.9rem 1.1rem 1.1rem}.cx strong{font-size:1.05rem;font-weight:700}
.btn{border-radius:999px;background:var(--brand)}.btn.sec{background:#fff;border:1px solid var(--border);color:var(--text)}
.mais{border-top:0}.mais>summary{background:var(--bg);border:1px solid var(--border);border-radius:999px;padding:0 1.1rem}
.ctrl button{background:#fff;border:1px solid var(--border);border-radius:999px}
.atualizado{color:var(--muted)}
.quem-sou{display:inline-flex;align-items:center;gap:.55rem;text-decoration:none;color:var(--text);margin-bottom:.7rem;padding:.2rem .8rem .2rem .2rem;background:#fff;border:1px solid var(--border);border-radius:999px;box-shadow:0 1px 3px rgba(15,23,42,.05)}
.quem-sou:hover{border-color:var(--brand)}
.avatar{position:relative;flex:none;width:34px;height:34px;border-radius:50%;background:var(--brand-soft);border:1.5px solid var(--brand);display:flex;align-items:center;justify-content:center;overflow:hidden;color:var(--brand-dark);font-weight:800;font-size:1.1rem}
.avatar img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.nome{display:flex;align-items:baseline;gap:.5rem;flex-wrap:wrap}.nome strong{line-height:1.2;font-size:.88rem;font-weight:600}.nome small{color:var(--brand-dark);font-weight:600;font-size:.78rem}
.selo-nota{display:inline-block;margin:.2rem 0 .6rem;padding:.35rem .9rem;background:var(--brand-soft);color:var(--brand-dark);border:1px solid #C5DADD;border-radius:999px;font-size:.85rem;font-weight:600}
.avatar svg{display:block}
.ver{display:inline-flex;align-items:center;gap:.4rem;margin-top:.5rem;font-size:.85rem;font-weight:600;color:var(--brand-dark)}
/* uma solucao por vez em qualquer tela: em telas maiores o painel fica mais estreito */
@media(min-width:640px){.trabalhos{max-width:560px}.cartao-t:hover{border-color:var(--brand)}}


.ctrl span{min-width:4.5rem;text-align:center;color:var(--muted);font-size:.85rem;font-weight:600}.ctrl button:disabled{opacity:.35;cursor:default}

/* inicial em tela cheia: cabecalho + carrossel ocupam a altura do aparelho; o rodape fica abaixo */
.inicio .tela-inicial{display:flex;flex-direction:column;min-height:100vh;min-height:100dvh}
.inicio header{width:100%;flex:none;padding-top:calc(.8rem + env(safe-area-inset-top));padding-bottom:.4rem}
.inicio header h1{font-size:1.4rem;margin-bottom:.3rem}.inicio header .sub{font-size:.85rem;line-height:1.4}
.inicio header .atualizado{display:none}.inicio header .aviso{margin-top:.4rem;padding:.3rem .6rem;font-size:.75rem}
.inicio .trabalhos{flex:1 0 auto;width:calc(100% - 1.5rem);display:flex;flex-direction:column;margin:.4rem auto .6rem;padding:.8rem 1rem .5rem}
.inicio .trabalhos h2{margin-bottom:0;font-size:1.3rem;font-weight:600;letter-spacing:-.01em;color:var(--ink)}.inicio .perso{margin:.2rem 0 0;font-size:.85rem;line-height:1.4;font-weight:400;color:var(--brand-dark)}
.inicio .carrossel{flex:1 0 auto;display:flex;flex-direction:column;margin-top:.5rem}
.inicio .carrossel .trilho{flex:1 0 auto;align-items:stretch;padding-top:.2rem;padding-bottom:.4rem}
.inicio .cartao-t{gap:.5rem;padding:.7rem;background:#F8FAFC}
.inicio .cartao-t .tit{font-size:1rem;line-height:1.25;text-align:center}
.inicio .cartao-t .ver{flex:none;display:flex;justify-content:center;align-items:center;min-height:44px;margin:0;border-radius:999px;background:var(--brand);color:#fff;font-weight:600;font-size:.95rem}
.brief{flex:1 0 auto;display:flex;flex-direction:column;gap:6px}
.brief .bloco{flex:1 0 auto;display:flex;align-items:center;gap:.7rem;padding:.4rem .7rem;background:#fff;border:1px solid var(--border);border-radius:14px;font-size:clamp(.8rem,1.9vh,1.05rem);line-height:1.35}
.brief .ico{flex:none;display:flex;color:var(--brand-dark)}.brief .ic{width:clamp(20px,3.6vh,34px);height:clamp(20px,3.6vh,34px)}
.brief .txt,.brief small,.brief b,.brief em{display:block}
.brief small{font-size:.66rem;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.brief b{font-size:1.5em;font-weight:650;line-height:1.15;letter-spacing:-.02em}
.brief em{font-style:normal;font-size:.72rem;line-height:1.3;color:var(--muted)}
.brief .res{background:#FFF7E6;border-color:var(--dourado-forte)}
@media(max-height:700px){.inicio header .sub+.sub{display:none}.brief{gap:4px}.brief .bloco{gap:.5rem;padding:.25rem .55rem;line-height:1.25}}
"""


def cards_linkedin(ms: list[dict]) -> str:
    L = ["# Cards de projeto para o LinkedIn", "",
         "Cada card cabe no campo de descrição do projeto. Publique um por vez (ordem sugerida abaixo), com o link do GitHub Pages e a imagem principal anexada.",
         "Todos os números são de dados sintéticos e o card diz isso. Não retire essa frase.", ""]
    for m in ms:
        L += [f"## {m['numero']}. {m['titulo']}", "", f"**Imagem para anexar:** `modulos/{m['pasta']}/imagens/{m['imagens'][0][0]}`", "", "**Texto:**", "", "```text",
              f"{m['resumo']}", "",
              f"Problema: {m['problema']}", "",
              "Solução:"] + [f"• {re_md(x)}" for x in m["faz"][:3]] + ["",
              "Resultado medido (dados sintéticos):"] + [f"• {v}: {t}" for v, t in m["destaques"]] + ["",
              f"Limitação que publiquei: {re_md(m['limitacoes'][0])[:400]}", "",
              f"Stack: {m['stack']}", "",
              "Todos os dados são sintéticos; o repositório não contém sistema, dados ou imagens reais.", "```", ""]
    return "\n".join(L)


def re_md(t: str) -> str:
    return t.replace("**", "").replace("`", "")


def posts(ms: list[dict]) -> str:
    L = ["# Posts de divulgação (um por módulo)", "",
         "Ritmo sugerido: um post a cada 7 a 10 dias, na ordem abaixo. Cada post abre com o problema, mostra um número, admite um erro e termina com o link. Anexe a imagem indicada. Ajuste o tom para o seu. O link já aponta para o site publicado.", ""]
    ordem = ["nota_fiscal", "custo_preco", "cameras"]
    por = {m["pasta"]: m for m in ms}
    ordem = [p for p in ordem if p in por]
    ganchos = {
        "nota_fiscal": "Digitar nota fiscal item por item é lento. Deixar a IA chutar o produto é pior.",
        "custo_preco": "O fornecedor aumentou o custo e o preço de venda ficou parado. Ninguém percebeu.",
        "cameras": "A câmera avisa o gestor no celular. Quem decide é ele.",
    }
    fecho = {
        "nota_fiscal": "O que deu errado: na primeira medição, a pontuação saturava e as sugestões erradas eram todas empates. A regra de empate nasceu daí.",
        "custo_preco": "O que deu errado: na minha simulação, a proposta por nota não ganhou da revisão trimestral em margem. O ganho está em outro lugar, e eu publiquei o resultado como saiu.",
        "cameras": "Limite importante: nenhuma margem de segurança cobre uma pessoa que o detector não viu. Por isso a retenção de imagens tem que ser curta.",
    }
    for idx, p in enumerate(ordem, 1):
        m = por[p]
        L += [f"## Post {idx}: {m['titulo']}", "", f"**Imagem:** `modulos/{p}/imagens/{m['imagens'][0][0]}`", "", "```text", ganchos[p], "",
              m["resumo"], ""] + [f"→ {v} {t}" for v, t in m["destaques"]] + ["", fecho[p], "",
              "Dados 100% sintéticos, com testes e as limitações no README.", "Código e medições: " + URL_SITE + "", "",
              "#AnáliseDeDados #Automação #Python #PowerBI #IA", "```", ""]
    return "\n".join(L)


def _icones_e_manifesto() -> None:
    """Icone generico (3 barras, paleta do portfolio) e manifesto para 'adicionar a tela inicial'. Nao usa logotipo nem nome comercial."""
    from PIL import Image, ImageDraw
    for tam in (180, 192, 512):
        img = Image.new("RGB", (tam, tam), "#0F172A")
        d = ImageDraw.Draw(img)
        larg, base = tam * 0.14, tam * 0.74
        for k, alt in enumerate((0.30, 0.46, 0.22)):
            x = tam * 0.27 + k * tam * 0.2
            d.rounded_rectangle([x, base - tam * alt * 1.1, x + larg, base], radius=tam * 0.03, fill="#FFFFFF" if k != 1 else "#2DD4BF")
        img.save(RAIZ / "docs" / "img" / f"icone_{tam}.png")
    manifesto = {"name": "Portfólio de módulos", "short_name": "Portfólio", "start_url": "./", "display": "standalone", "lang": "pt-BR",
                 "background_color": "#FFFFFF", "theme_color": "#0F172A",
                 "icons": [{"src": "img/icone_192.png", "sizes": "192x192", "type": "image/png"}, {"src": "img/icone_512.png", "sizes": "512x512", "type": "image/png"}]}
    (RAIZ / "docs" / "manifest.webmanifest").write_text(json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")


def versionar_estaticos() -> None:
    """Poe ?v=<conteudo> nos links de CSS e JS, para o navegador nao juntar pagina nova com arquivo antigo."""
    docs = RAIZ / "docs"

    def marca(m):
        arq = docs / m[2]
        if not arq.exists():
            return m[0]
        v = hashlib.sha1(arq.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:8]
        return f'{m[1]}="{m[2]}?v={v}"'

    for pagina in docs.glob("*.html"):
        txt = pagina.read_bytes().decode("utf-8")
        novo = re.sub(r'(href|src)="((?:css|js)/[\w-]+\.(?:css|js))(?:\?v=\w+)?"', marca, txt)
        if novo != txt:
            pagina.write_bytes(novo.encode("utf-8"))


def main() -> None:
    ms_todos = montar()
    ms = [m for m in ms_todos if m["pasta"] not in SEGURADOS | OCULTOS]
    for m in ms:
        (RAIZ / "modulos" / m["pasta"] / "README.md").write_text(readme_modulo(m), encoding="utf-8")
    (RAIZ / "README.md").write_text(readme_raiz(ms), encoding="utf-8")
    (RAIZ / "docs" / "css").mkdir(parents=True, exist_ok=True)
    (RAIZ / "docs" / "img").mkdir(parents=True, exist_ok=True)
    (RAIZ / "docs" / "css" / "site.css").write_text(CSS, encoding="utf-8")
    for m in ms:
        for arq, *_ in m["imagens"]:
            shutil.copy2(RAIZ / "modulos" / m["pasta"] / "imagens" / arq, RAIZ / "docs" / "img" / f"{m['pasta']}__{arq}")
    (RAIZ / "docs" / "index.html").write_text(site(ms), encoding="utf-8")
    data = datetime.date.today().strftime("%d/%m/%Y")
    for nome in ("leitura_documentos.html", "fluxo_caixa_caso.html", "escala_equipe.html", "cardapio_digital.html", "cameras_caso.html", "sobre.html"):
        caso = RAIZ / "docs" / nome
        if caso.exists():
            txt = re.sub(r"<!--data-->.*?<!--/data-->", f"<!--data-->{data}<!--/data-->", caso.read_text(encoding="utf-8"))
            if caso.name in PAGINAS:
                txt = re.sub(r"<!--fluxo-->.*?<!--/fluxo-->", lambda _: f"<!--fluxo-->{fluxo(PAGINAS[caso.name])}<!--/fluxo-->", txt, flags=re.S)
            foto = '<img src="img/perfil.webp" alt="">' if (RAIZ / "docs" / "img" / "perfil.webp").exists() else ""
            txt = re.sub(r"<!--foto-->.*?<!--/foto-->", f"<!--foto-->{foto}<!--/foto-->", txt)
            caso.write_text(txt, encoding="utf-8")
    _icones_e_manifesto()
    versionar_estaticos()
    (RAIZ / "docs" / ".nojekyll").write_text("", encoding="utf-8")
    (RAIZ / "linkedin").mkdir(exist_ok=True)
    (RAIZ / "linkedin" / "cards_projetos.md").write_text(cards_linkedin(ms), encoding="utf-8")
    (RAIZ / "linkedin" / "posts.md").write_text(posts(ms), encoding="utf-8")
    print("Documentação gerada:", ", ".join(m["pasta"] for m in ms))


if __name__ == "__main__":
    main()
