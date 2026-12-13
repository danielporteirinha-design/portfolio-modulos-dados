"""Gera README de cada modulo, README da raiz, o site (docs/) e os textos do LinkedIn (linkedin/).

TODO numero publicado vem dos arquivos modulos/*/resultados/metricas.json: se a medicao mudar, rode
`python rodar_tudo.py` e depois `python gerar_documentacao.py` e os textos acompanham.

Uso:  python gerar_documentacao.py
"""
from __future__ import annotations

import datetime
import html
import json
import re
import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
AVISO = "Todos os dados deste repositório são **sintéticos** (gerados com semente fixa). Nada aqui representa empresa, cliente, fornecedor ou pessoa real."


# Materiais seguros (nao aparecem no site, README raiz nem textos do LinkedIn). Esvazie para voltar a publicar.
SEGURADOS = {"fluxo_caixa"}
HOLD_FLUXO = "fluxo_caixa" in SEGURADOS

URL_SITE = "https://danielporteirinha-design.github.io/portfolio-modulos-dados/"


def pct(v: float, casas: int = 1) -> str:
    return f"{v * 100:.{casas}f}".replace(".", ",") + "%"


def brl(v: float) -> str:
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def carregar(nome: str) -> dict:
    return json.loads((RAIZ / "modulos" / nome / "resultados" / "metricas.json").read_text(encoding="utf-8"))


def montar() -> list[dict]:
    f, n, c, i, k = (carregar(x) for x in ("fluxo_caixa", "nota_fiscal", "custo_preco", "cadastro_imagem", "cameras"))
    b, s = f["metricas_backtest"], f["simulador"]
    nr = n["regra_de_empate"]
    sem, com = nr["sem_a_regra"], nr["com_a_regra"]
    pol = c["politicas"]
    A, B1, B2 = (pol["A_revisao_manual_trimestral"], pol["B1_proposta_por_nota_age_abaixo_do_minimo"], pol["B2_proposta_por_nota_age_abaixo_da_meta"])
    fq, rc, lim = i["filtro_de_qualidade"], i["recorte_fotos_boas"], i["limiar_de_nitidez"]
    an, fl, vf = k["anonimizacao"], k["fila"], k["verificacao_por_foto"]
    cob = an["cobertura_margem_20pct"]

    return [
        {
            "pasta": "fluxo_caixa", "numero": 1, "titulo": "Fluxo de caixa projetado com conferência da previsão",
            "resumo": "Projeta o saldo dos próximos 28 dias em três cenários, mede quanto a previsão errou semana a semana e simula uma compra à vista contra parcelada.",
            "problema": "Saber se o caixa aguenta as próximas semanas, e quanto confiar nessa previsão. Uma projeção sem erro medido é só uma opinião com gráfico.",
            "faz": [
                "Projeta o saldo diário a partir de recebíveis por forma de pagamento (prazo e taxa vêm de cadastro, não do código), compras previstas e despesas de calendário.",
                "Gera três cenários: cauteloso (−5% nas vendas), provável e otimista (+5%).",
                "**Conferência da previsão:** a cada domingo, prevê a semana seguinte só com os dados disponíveis até ali e compara com o realizado (backtest).",
                "Simulador de compra: compara pagar à vista ou parcelado sobre o saldo projetado, com o menor saldo, os dias no vermelho e um veredito em uma frase.",
                "**Versão interativa** (`docs/interativo.html`): o visitante escolhe a semana de corte, o horizonte e os cenários, compara com o realizado e simula uma compra, tudo no navegador. O simulador em JavaScript é testado contra o Python (20 casos).",
                "**Telas reais do sistema** (computador e celular), geradas com dados fictícios: ver `comum/telas_do_sistema.md`.",
            ],
            "regras": [
                "Venda prevista de um dia = média dos mesmos dias da semana nas 4 últimas semanas (regra simples e auditável).",
                "**Sem vazamento de futuro:** há um teste automático que altera os dados posteriores ao corte e exige que a projeção não mude.",
                "Horizonte além do calendário conhecido e histórico insuficiente geram erro com mensagem clara, não um número inventado.",
                "O simulador só lê e calcula: não grava nada.",
            ],
            "medicao": f["como_medir"],
            "resultados": [
                ("Semanas avaliadas no backtest", f"{b['semanas_avaliadas']}"),
                ("Acerto da previsão de vendas (semanal)", pct(b["acerto_previsao_semanal"])),
                ("Erro da previsão de vendas (diário, WAPE)", pct(b["wape_vendas_diario"])),
                ("Erro médio absoluto do saldo no fim da semana", f"{brl(b['erro_medio_absoluto_saldo_fim_semana_brl'])} ({pct(b['erro_saldo_sobre_venda_semanal_media'])} das vendas semanais)"),
                ("Viés do saldo (média dos erros)", brl(b["vies_saldo_fim_semana_brl"])),
                ("Saldos reais dentro da faixa cauteloso–otimista", pct(b["cobertura_faixa_cenarios"])),
                ("Alertas de saldo negativo emitidos / ocorridos", f"{b['semanas_com_alerta_saldo_negativo']} / {b['semanas_com_saldo_negativo_real']} (precisão {pct(b['precisao_alerta'], 0)}, revocação {pct(b['revocacao_alerta'], 0)})"),
                (f"Simulador: compra de {brl(s['valor_compra'])} em {s['parcelas']}x a {pct(s['juros_ao_mes'], 0)} a.m.", f"à vista: menor saldo {brl(s['a_vista']['menor_saldo'])} ({s['a_vista']['dias_negativos']} dias negativos); parcelado: menor saldo {brl(s['parcelado']['menor_saldo'])}. Veredito: {s['veredito']}"),
            ],
            "destaques": [(pct(b["acerto_previsao_semanal"]), "acerto da previsão semanal de vendas"), (brl(b["erro_medio_absoluto_saldo_fim_semana_brl"]), "erro médio do saldo no fim da semana"), (f"{b['revocacao_alerta']:.0%}".replace(".", ","), "dos saldos negativos reais foram alertados")],
            "imagens": [
                ("fluxo_projetado_28_dias.png", "Fluxo de caixa projetado em 28 dias com três cenários", "Uso: saldo realizado, projeção provável e faixa cauteloso–otimista, com o menor saldo destacado."),
                ("previsao_vs_realizado.png", "Previsão de vendas contra realizado por semana", "Medição: previsão contra realizado, semana a semana."),
                ("erro_saldo_fim_semana.png", "Erro do saldo projetado no fim da semana", "Medição: erro do saldo projetado, em reais, a cada semana do backtest."),
                ("simulador_compra.png", "Simulador de compra à vista contra parcelada", "Uso: efeito da compra à vista e da parcelada sobre o saldo projetado."),
            ],
            "limitacoes": [
                f"**A data do gráfico e a do simulador foram escolhidas para ilustrar** (a do fluxo é a de menor saldo cauteloso entre as 8 últimas semanas; a do simulador é uma em que a decisão muda, {f['data_demonstracao_simulador']}). Não são datas típicas. As métricas de backtest, ao contrário, cobrem todas as {b['semanas_avaliadas']} semanas.",
                f"A faixa cauteloso–otimista (±5%) é estreita: contém só {pct(b['cobertura_faixa_cenarios'], 0)} dos saldos reais. Uma faixa calibrada pelo erro histórico seria o próximo passo.",
                f"Dos {b['semanas_com_alerta_saldo_negativo']} alertas de saldo negativo, {b['semanas_com_alerta_saldo_negativo'] - b['alertas_corretos']} foram falsos alarmes (precisão {pct(b['precisao_alerta'], 0)}).",
                "Dados sintéticos com sazonalidade semanal simples; não modela feriados, festas nem mudanças de preço.",
            ],
            "stack": "Python, pandas, NumPy, Matplotlib, pytest",
        },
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
            "pasta": "cadastro_imagem", "numero": 4, "titulo": "Cadastro de imagem de produto",
            "resumo": "Barra foto ruim com motivo, recorta o produto do fundo e padroniza a imagem em 800×800, tudo localmente.",
            "problema": "Foto de produto tirada no balcão vem desfocada, escura, pequena ou com fundo bagunçado. Cadastrar assim polui o cardápio e o catálogo.",
            "faz": [
                "Filtro de qualidade: resolução mínima, nitidez (variância do laplaciano) e brilho médio. Foto reprovada volta com o motivo.",
                "Remoção de fundo: ajusta o plano do fundo pelas bordas, separa o produto, descarta sombras e fica com o maior componente.",
                "Padronização: recorte com margem, quadrado 800×800 com fundo branco e uma versão PNG transparente.",
            ],
            "regras": [
                "Tudo roda localmente: nenhuma foto é enviada a serviço externo.",
                "O resultado é uma proposta: o operador vê antes e depois e confirma.",
                "Foto reprovada nunca some em silêncio: o operador sabe o que refazer.",
                "O limiar de nitidez é **calibrado em um lote separado**, não nas fotos avaliadas.",
            ],
            "medicao": i["como_medir"],
            "resultados": [
                ("Fotos no lote de teste", f"{i['fotos']} ({i['fotos_boas']} boas e {i['fotos_com_defeito']} com defeito conhecido)"),
                ("Defeitos barrados pelo filtro", f"{fq['defeitos_reprovados']} de {i['fotos_com_defeito']}, todos pelo motivo certo"),
                ("Fotos boas reprovadas por engano", f"{fq['fotos_boas_reprovadas_por_engano']} de {i['fotos_boas']}"),
                ("Recorte: IoU mediano contra o gabarito", f"{rc['iou_mediano']:.3f}".replace(".", ",")),
                (f"Recortes com IoU ≥ 0,90", f"{rc['fotos_com_iou_maior_que_0.9']} de {rc['fotos_avaliadas']}"),
                ("Pior recorte (IoU mínimo)", f"{rc['iou_minimo']:.2f}".replace(".", ",")),
                ("Tempo por foto (mediano)", f"{i['tempo_por_foto_ms']['mediano']:.1f} ms".replace(".", ",")),
            ],
            "destaques": [(f"{fq['defeitos_reprovados']}/{i['fotos_com_defeito']}", "defeitos barrados com o motivo certo"), (f"{rc['fotos_com_iou_maior_que_0.9']}/{rc['fotos_avaliadas']}", "recortes com IoU ≥ 0,90"), (f"{rc['iou_mediano']:.2f}".replace(".", ","), "IoU mediano do recorte")],
            "imagens": [
                ("antes_e_depois.png", "Fotos originais e padronizadas, com duas reprovadas", "Uso: antes e depois, com duas fotos reprovadas e um recorte que falhou."),
                ("medicao_recorte_e_filtro.png", "Histograma de IoU e acerto do filtro por tipo de defeito", "Medição: qualidade do recorte (IoU) e decisões do filtro por tipo de defeito."),
            ],
            "limitacoes": [
                f"**Falha de calibração registrada:** o primeiro limiar de nitidez era um palpite ({lim['primeira_tentativa_palpite']['limiar']:.0f}) e reprovou {lim['primeira_tentativa_palpite']['fotos_boas_reprovadas_por_engano']} de {lim['primeira_tentativa_palpite']['fotos_boas']} fotos boas. A causa: a variância do laplaciano depende do conteúdo (garrafas lisas ficam em 41–60 mesmo nítidas). O limiar foi calibrado em outro lote ({str(round(lim['calibrado_em_lote_separado'], 1)).replace('.', ',')}); agora são {lim['apos_calibracao']['fotos_boas_reprovadas_por_engano']} falsos alarmes.",
                "Os defeitos sintéticos (desfoque forte, escuro, miniatura) são fáceis de separar; com fotos reais a fronteira entre “ruim” e “aceitável” é mais difusa e o limiar precisa ser calibrado com fotos da própria operação.",
                f"O pior recorte (IoU {str(round(rc['iou_minimo'], 2)).replace('.', ',')}) ocorreu com embalagem de cor parecida com o fundo: o método só distingue o produto pela cor. Fundos muito texturizados e produtos transparentes não foram testados.",
                "Fotos sintéticas têm formas simples e sem texto; não representam a variedade de embalagens reais.",
            ],
            "stack": "Python, Pillow, NumPy, SciPy, Matplotlib, pytest",
        },
        {
            "pasta": "cameras", "numero": 5, "titulo": "IA em câmeras de monitoramento, com privacidade por padrão",
            "resumo": "Anonimiza pessoas no próprio computador, conta fluxo e fila sem guardar imagem e trata a verificação por foto como indício para revisão humana. Sem reconhecimento facial.",
            "problema": "Câmeras geram imagem de clientes e de funcionários. O valor está em contagens e verificações pontuais (fila no caixa, bancada higienizada), não em guardar vídeo de pessoas.",
            "faz": [
                "**Anonimização:** pixeliza em grade toda pessoa detectada, com margem de segurança, antes de o quadro sair do computador local.",
                "**Fluxo e fila:** trabalha só com contagens por minuto e dispara alerta quando a zona do caixa passa do limite por alguns minutos seguidos.",
                "**Verificação por foto:** contrato com três estados (feito, não feito, não deu para ver) e proteções para a resposta de um modelo.",
            ],
            "regras": [
                "**Não existe reconhecimento facial neste repositório.** Nenhuma função identifica quem é a pessoa.",
                "Nenhuma imagem de pessoa real é usada: as cenas são silhuetas abstratas geradas por código.",
                "Dúvida vira “não deu para ver”; “não feito” é indício para revisão humana, nunca prova, e nunca aplica penalidade sozinho.",
                "Resposta inválida do modelo nunca quebra o fluxo.",
                "Fila e fluxo guardam apenas contagens por minuto.",
            ],
            "medicao": k["como_medir"],
            "resultados": [
                ("Pixels de pessoa anonimizados, margem de 20% e erro de posição de 6%", f"detector que acerta 90%: {pct(cob['recall_90%'])} · 95%: {pct(cob['recall_95%'])} · 99%: {pct(cob['recall_99%'])}"),
                ("Detalhe fino restante nas caixas / quadro fora delas", f"{pct(an['verificacao_cena_exemplo']['detalhe_fino_restante_nas_caixas'], 0)} do original / {'idêntico' if an['verificacao_cena_exemplo']['fora_das_caixas_identico'] else 'alterado'}"),
                ("Minutos em alerta de fila (dia simulado)", f"1 caixa: {fl['alerta_minutos']['1_caixa']} · 2 caixas: {fl['alerta_minutos']['2_caixas']}"),
                ("Espera média no caixa", f"1 caixa: {str(fl['espera_media_min']['1_caixa']).replace('.', ',')} min · 2 caixas: {str(fl['espera_media_min']['2_caixas']).replace('.', ',')} min"),
                (f"Verificação por foto, limite {vf['limite']:.2f} (modelo hipotético)".replace(".", ","), f"decide {pct(vf['cobertura'], 0)} das fotos e erra {pct(vf['erro_entre_decididas'])} das decididas (sem limite: {pct(vf['erro_sem_limite'])})"),
            ],
            "destaques": [(pct(cob["recall_95%"], 0), "dos pixels de pessoa cobertos com detector de 95% de acerto"), (f"{fl['alerta_minutos']['1_caixa']} → {fl['alerta_minutos']['2_caixas']}", "minutos em alerta de fila, 1 caixa contra 2"), ("0", "imagens de pessoas reais e rostos identificados")],
            "imagens": [
                ("anonimizacao_antes_depois.png", "Quadro original, anonimizado e anonimizado com uma pessoa não detectada", "Uso: a mesma cena original, anonimizada e com uma pessoa não detectada (falso negativo)."),
                ("cobertura_anonimizacao.png", "Cobertura de pixels de pessoa por margem e por acerto do detector", "Medição: cobertura de pixels de pessoa em função da margem e do acerto do detector."),
                ("fila_no_caixa.png", "Fila no caixa ao longo do dia com 1 e com 2 caixas", "Uso e medição: fila ao longo do dia e minutos em alerta por hora, com 1 e com 2 caixas."),
                ("limite_de_confianca.png", "Troca entre fotos decididas e erro ao variar o limite de confiança", "Medição: como o limite de confiança troca cobertura por erro (modelo hipotético)."),
            ],
            "limitacoes": [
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
        figuras = "".join(
            f'<figure><div class="rolagem"><a class="zoom" href="img/{m["pasta"]}__{a}" aria-label="Abrir imagem em tamanho real: {e(alt)}">'
            f'<img src="img/{m["pasta"]}__{a}" alt="{e(alt)}" loading="lazy"></a></div><figcaption>{e(leg)} <em>No celular: deslize para o lado ou toque para abrir em tamanho real.</em></figcaption></figure>'
            for a, alt, leg in m["imagens"])
        linhas = "".join(f"<tr><th scope='row'>{e(a)}</th><td>{e(b)}</td></tr>" for a, b in m["resultados"])
        lim = "".join(f"<li>{_md(x)}</li>" for x in m["limitacoes"])
        regras = "".join(f"<li>{_md(x)}</li>" for x in m["regras"])
        curto = m["titulo"].split(":")[0].split(" com ")[0]
        v0, t0 = m["destaques"][0]
        indice.append(f'<li><a href="#{m["pasta"]}"><span class="n">{m["numero"]}</span><span class="it"><strong>{e(curto)}</strong><small>{e(v0)} · {e(t0)}</small></span></a></li>')
        secoes.append(f"""<section id="{m['pasta']}">
<h2><span class="n">{m['numero']}</span><span>{e(m['titulo'])}</span></h2>
<p class="lead">{e(m['resumo'])}</p>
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
    cartao_caso = ('<a class="cartao-t" href="leitura_documentos.html"><img src="img/leitura/leitura_03.webp" alt="Tela Lançar despesa no celular" loading="eager">'
                   '<span class="cx"><small>Estudo de caso</small><strong>Leitura de notas e boletos</strong>'
                   '<span class="kpi">Foto ou PDF <em>a IA lê, a pessoa confere</em></span></span></a>')
    cartao_fluxo = ('<a class="cartao-t" href="fluxo_caixa_caso.html"><img src="img/fluxo/fluxo_02.webp" alt="Gráfico de saldo previsto com três cenários" loading="lazy">'
                    '<span class="cx"><small>Estudo de caso</small><strong>Fluxo de caixa projetado</strong>'
                    '<span class="kpi">Saldo dia a dia <em>três cenários e alertas</em></span></span></a>')
    cartoes_carrossel = cartao_caso + cartao_fluxo + "".join(
        f'<a class="cartao-t" href="#{m["pasta"]}"><img src="img/{m["pasta"]}__{m["imagens"][0][0]}" alt="{e(m["imagens"][0][1])}" loading="lazy">'
        f'<span class="cx"><small>Módulo {m["numero"]}</small><strong>{e(m["titulo"].split(":")[0].split(" com ")[0])}</strong>'
        f'<span class="kpi">{e(m["destaques"][0][0])} <em>{e(m["destaques"][0][1])}</em></span></span></a>'
        for i, m in enumerate(ms))
    if not HOLD_FLUXO:
      cartoes_carrossel += '<a class="cartao-t" href="interativo.html"><img src="img/sistema/fluxo_mobile.webp" alt="Tela de fluxo de caixa no celular" loading="lazy"><span class="cx"><small>Interativo</small><strong>Projeção e simulador</strong><span class="kpi">Teste no navegador <em>filtros e compra à vista ou parcelada</em></span></span></a>'
    nav = "".join(f'<a href="#{m["pasta"]}">{m["numero"]}. {e(m["titulo"].split(":")[0].split(" com ")[0])}</a>' for m in ms)
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Portfólio de módulos: dados, automação e IA com controle humano</title>
<meta name="description" content="Módulos de dados e automação para varejo, com dados sintéticos, medição de resultado e limitações publicadas.">
<meta name="theme-color" content="#FFFFFF"><meta name="color-scheme" content="light">
<link rel="manifest" href="manifest.webmanifest"><link rel="icon" href="img/icone_192.png"><link rel="apple-touch-icon" href="img/icone_180.png">
<link rel="stylesheet" href="css/site.css"></head><body>
<a class="pular" href="#conteudo">Ir para o conteúdo</a>
<header><p class="eyebrow">Daniel Sarmento</p><h1>Dados, automação e IA com controle humano</h1><p class="sub">Gestão de operação e desenvolvimento de sistemas para varejo alimentício. Graduando em Ciência de Dados.</p>
<p class="atualizado">Última atualização: {hoje}</p>
<p class="aviso">Todos os dados deste portfólio são sintéticos. Nenhuma empresa, cliente, fornecedor ou pessoa real, e nenhum reconhecimento facial.</p></header>
<section class="trabalhos destaque-caso" aria-labelledby="t-dest"><h2 id="t-dest"><span class="rot">EM DESTAQUE</span><span>Dois estudos de caso do sistema de gestão</span></h2>
<p><strong>Leitura de notas e boletos:</strong> a pessoa fotografa o documento, a IA preenche fornecedor, itens e vencimentos, e nada é gravado antes da conferência humana. <strong>Fluxo de caixa:</strong> projeção diária do saldo para saber em qual dia o caixa aperta. Telas e documentos fictícios.</p>
<p class="chamada"><a href="leitura_documentos.html"><span><strong>Ler o estudo de caso</strong><br>Passo a passo com 23 telas, prevenção de duplicidade e integração com contas a pagar</span><span aria-hidden="true">→</span></a></p>
<p class="chamada"><a href="fluxo_caixa_caso.html"><span><strong>Ler o estudo de caso: fluxo de caixa projetado</strong><br>Saldo dia a dia, três cenários, alertas e sugestões de remanejamento (18 telas)</span><span aria-hidden="true">→</span></a></p></section>
<section class="sobre" aria-labelledby="t-sobre"><h2 id="t-sobre"><span class="rot">SOBRE</span><span>Gestor que programa, programador que conhece a operação</span></h2>
<p>Atuo na operação de varejo alimentício desde 1999 e hoje faço a gestão de dados e sistemas de uma empresa com matriz e duas filiais. Isso me dá o contexto para escrever software que resolve problema de balcão, estoque e caixa, e a disciplina para medir se resolveu.</p>
<div class="indic"><div class="num"><strong>25+ anos</strong><span>na operação de varejo alimentício</span></div><div class="num"><strong>3 lojas</strong><span>com sistemas que desenvolvi em uso</span></div><div class="num"><strong>−70%</strong><span>no tempo de emissão de relatórios, em sistema multiusuário (Excel/VBA e Access)</span></div><div class="num"><strong>300+</strong><span>alunos de Excel, do básico ao avançado</span></div></div>
<div class="duplo"><div class="perfil"><small>Como gestor</small><ul><li>Gestão da operação de matriz e filiais: compras, produção, estoque, equipe e caixa</li><li>Decisão com dados: indicadores financeiros e operacionais em Power BI</li><li>Pontos de controle, rotinas de conferência e validação com o contador</li></ul></div>
<div class="perfil"><small>Como programador</small><ul><li>Sistema de gestão web (Python e Django) e aplicações em React, TypeScript e Firebase</li><li>Automação em Excel/VBA, Access e SQL; ETL com Power Query</li><li>IA como apoio, com decisão humana, testes e histórico auditável</li></ul></div></div>
<ul class="fatos"><li><strong>Formação</strong>Ciência de Dados, Estácio (2026 a 2028)</li><li><strong>Também</strong>Técnico em Gestão de Negócios; IA aplicada (IA Express, 2026)</li></ul>
<p class="links"><a class="btn" href="https://www.linkedin.com/in/daniel-sarmento-4a50b0169">LinkedIn</a>{"" if HOLD_FLUXO else '<a class="btn sec" href="interativo.html">Experimente os simuladores</a>'}<a class="btn sec" href="ganho_tempo.html">Nota fiscal com IA: ganho de tempo</a></p></section>
<section class="trabalhos" aria-labelledby="t-trab"><h2 id="t-trab"><span class="rot">TRABALHOS</span><span>Módulos já realizados</span></h2>
<div class="carrossel" id="carrossel" role="region" aria-roledescription="carrossel" aria-label="Trabalhos realizados">
<div class="trilho" id="trilho" tabindex="0">{cartoes_carrossel}</div>
<div class="ctrl"><button type="button" id="ant" aria-label="Trabalho anterior">←</button><div class="pontos" id="pontos"></div><button type="button" id="prox" aria-label="Próximo trabalho">→</button><button type="button" id="pausa" aria-pressed="false" aria-label="Pausar rotação automática">Pausar</button></div></div></section>
<nav aria-label="Módulos"><a href="leitura_documentos.html">Leitura de documentos</a><a href="fluxo_caixa_caso.html">Fluxo de caixa</a>{nav}{"" if HOLD_FLUXO else '<a class="destaque" href="interativo.html">Experimente</a>'}</nav>
<main id="conteudo">
<section class="intro"><p>Cada módulo é independente e foi reconstruído do zero a partir de um problema real de gestão. Todos têm testes, uma medição explícita do resultado e uma seção honesta sobre o que não funcionou.</p>
{"" if HOLD_FLUXO else '<p class="chamada"><a href="interativo.html"><span><strong>Experimente no navegador</strong><br>Projeção de caixa com filtros e simulador de compra à vista ou parcelada</span><span aria-hidden="true">→</span></a></p>'}
</section>
{''.join(secoes)}
</main>
<footer><p class="atualizado">Última atualização: {hoje}</p><p>Daniel Sarmento · <a href="https://www.linkedin.com/in/daniel-sarmento-4a50b0169">LinkedIn</a></p>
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
.carrossel{margin:1rem -1.25rem 0}
.trilho{display:flex;gap:.8rem;overflow-x:auto;scroll-snap-type:x mandatory;scroll-behavior:smooth;padding:.3rem 1.25rem 1rem;scrollbar-width:none;-webkit-overflow-scrolling:touch}.trilho::-webkit-scrollbar{display:none}
.cartao-t{flex:0 0 76%;max-width:290px;scroll-snap-align:center;display:flex;flex-direction:column;border:1px solid var(--border);border-radius:18px;overflow:hidden;text-decoration:none;color:var(--text);background:#fff;box-shadow:0 2px 10px rgba(15,23,42,.05)}
.cartao-t img{width:100%;aspect-ratio:16/10;object-fit:cover;object-position:top left;display:block;background:var(--card)}
.cx{display:flex;flex-direction:column;gap:.2rem;padding:.8rem .95rem 1rem}.cx small{font-size:.68rem;text-transform:uppercase;letter-spacing:.09em;color:var(--brand);font-weight:600}.cx strong{font-size:.98rem;line-height:1.3;font-weight:600}
.kpi{font-weight:650;font-size:1.25rem;font-variant-numeric:tabular-nums;margin-top:.4rem;letter-spacing:-.01em}.kpi em{display:block;font-style:normal;font-weight:400;color:var(--muted);font-size:.78rem;letter-spacing:0}
.ctrl{display:flex;align-items:center;justify-content:center;gap:.5rem;padding:0 1.25rem}
.ctrl button{min-height:44px;min-width:44px;border:0;background:var(--card);border-radius:12px;font:inherit;font-size:.85rem;font-weight:500;color:var(--text);cursor:pointer;padding:0 .8rem}
.pontos{display:flex;gap:.1rem}.pontos button{min-width:22px;min-height:44px;border:0;background:none;padding:0;position:relative}.pontos button::after{content:"";position:absolute;left:50%;top:50%;width:6px;height:6px;margin:-3px;border-radius:50%;background:#CBD5E1}.pontos button[aria-current="true"]::after{background:var(--brand);width:16px;border-radius:4px;margin-left:-8px}
footer{max-width:var(--col);margin:0 auto;color:var(--muted);padding:1.4rem 1.25rem calc(2.5rem + env(safe-area-inset-bottom));font-size:.82rem}footer p{margin:.3rem 0}
a{color:var(--brand-dark)}
a:focus-visible,summary:focus-visible,input:focus-visible,select:focus-visible,button:focus-visible{outline:3px solid var(--dourado-forte);outline-offset:2px}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}.trilho{scroll-behavior:auto}}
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
    ordem = ["fluxo_caixa", "nota_fiscal", "custo_preco", "cadastro_imagem", "cameras"]
    por = {m["pasta"]: m for m in ms}
    ordem = [p for p in ordem if p in por]
    ganchos = {
        "fluxo_caixa": "Uma projeção de caixa sem erro medido é só uma opinião com gráfico.",
        "nota_fiscal": "Digitar nota fiscal item por item é lento. Deixar a IA chutar o produto é pior.",
        "custo_preco": "O fornecedor aumentou o custo e o preço de venda ficou parado. Ninguém percebeu.",
        "cadastro_imagem": "Foto de produto tirada no balcão polui qualquer catálogo.",
        "cameras": "Câmera com IA não precisa guardar o rosto de ninguém.",
    }
    fecho = {
        "fluxo_caixa": "O que eu aprendi: a faixa de cenários que desenhei cobre só 58% dos saldos reais. Está publicado como limitação.",
        "nota_fiscal": "O que deu errado: na primeira medição, a pontuação saturava e as sugestões erradas eram todas empates. A regra de empate nasceu daí.",
        "custo_preco": "O que deu errado: na minha simulação, a proposta por nota não ganhou da revisão trimestral em margem. O ganho está em outro lugar, e eu publiquei o resultado como saiu.",
        "cadastro_imagem": "O que deu errado: meu limiar de nitidez era um palpite e reprovou 27% das fotos boas. Passei a calibrar em um lote separado.",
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


def main() -> None:
    ms_todos = montar()
    ms = [m for m in ms_todos if m["pasta"] not in SEGURADOS]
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
    for nome in ("leitura_documentos.html", "fluxo_caixa_caso.html"):
        caso = RAIZ / "docs" / nome
        if caso.exists():
            caso.write_text(re.sub(r"<!--data-->.*?<!--/data-->", f"<!--data-->{data}<!--/data-->", caso.read_text(encoding="utf-8")), encoding="utf-8")
    _icones_e_manifesto()
    (RAIZ / "docs" / ".nojekyll").write_text("", encoding="utf-8")
    (RAIZ / "linkedin").mkdir(exist_ok=True)
    (RAIZ / "linkedin" / "cards_projetos.md").write_text(cards_linkedin(ms), encoding="utf-8")
    (RAIZ / "linkedin" / "posts.md").write_text(posts(ms), encoding="utf-8")
    print("Documentação gerada:", ", ".join(m["pasta"] for m in ms))


if __name__ == "__main__":
    main()
