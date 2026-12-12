"""Gera os QUADROS (1920x1080) do video do modulo de nota fiscal + roteiro_quadros.md.

Tudo aqui usa DADOS FICTICIOS: fornecedores, marcas, notas e valores sao inventados. Nada vem de
documento fiscal, sistema ou cliente real. Os numeros exibidos sao lidos de resultados/*.json e *.csv
(gerados por executar.py e gerar_historico.py) ou calculados na hora pelas funcoes do modulo.

Uso:  python gerar_quadros.py     (rode antes executar.py e gerar_historico.py)
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Rectangle

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ.parents[1]))
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ.parent / "custo_preco"))
from comum.estilo import PALETA as P  # noqa: E402
from historico_ia import Registro  # noqa: E402
from pareamento import Produto, extrair_fator_caixa, extrair_tamanho, sugerir, tokens_expandidos  # noqa: E402
from precificacao import RegraCategoria, custo_unitario, propor  # noqa: E402

SAIDA = RAIZ / "quadros"
FUNDO, CARD = "#F4F5F7", "#ffffff"   # fundo e superficie do sistema de origem
TOTAL = 16
FARDO, FATOR_EX = Decimal("33.60"), 12   # exemplo ficticio dos quadros 8 a 10
CUSTO_ANTERIOR_EX, PRECO_ATUAL_EX = Decimal("2.66"), Decimal("4.50")
ROTEIRO: list[dict] = []


def brl(v) -> str:
    return "R$ " + f"{float(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pcts(v: float, casas: int = 1) -> str:
    return f"{v * 100:.{casas}f}".replace(".", ",") + "%"


def quadro(n: int, etapa: str, titulo: str, escuro: bool = False):
    fig = plt.figure(figsize=(19.2, 10.8), dpi=100, facecolor=P["chocolate"] if escuro else FUNDO)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 192); ax.set_ylim(108, 0); ax.axis("off")
    cor = "white" if escuro else P["tinta"]
    if not escuro:
        ax.add_patch(Rectangle((0, 0), 192, 3, color=P["chocolate"])); ax.add_patch(Rectangle((0, 3), 192, 0.8, color=P["dourado"]))
        ax.text(10, 13, etapa.upper(), fontsize=17, color=P["mel"], fontweight="bold", va="center")
        ax.text(10, 24, titulo, fontsize=37, color=cor, fontweight="bold", va="center")
        for i in range(TOTAL):
            ax.add_patch(Rectangle((10 + i * 4.2, 101.5), 3.4, 0.9, color=P["mel"] if i < n else P["grade"]))
        ax.text(182, 102, f"{n}/{TOTAL}", fontsize=14, color=P["texto_suave"], ha="right", va="center")
        ax.text(10, 105.6, "Dados fictícios para demonstração · fornecedores, marcas e valores inventados", fontsize=12, color=P["cinza"], va="center")
    return fig, ax


def caixa(ax, x, y, w, h, fc=CARD, ec=P["grade"], lw=1.5, r=1.2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw))


def txt(ax, x, y, s, size=20, cor=None, peso="normal", ha="left", va="center", **kw):
    cor = P["mel_escuro"] if cor == P["mel"] else cor   # texto usa o tom escuro da marca (contraste)
    s = s.replace("$", r"\$")  # evita que dois "R$" na mesma linha virem formula matematica
    ax.text(x, y, s, fontsize=size, color=cor or P["tinta"], fontweight=peso, ha=ha, va=va, **kw)


def pill(ax, x, y, w, s, cor, h=4.6, size=15):
    caixa(ax, x, y - h / 2, w, h, fc=cor, ec="none", r=h / 2)
    txt(ax, x + w / 2, y, s, size=size, cor="white", peso="bold", ha="center")


def tarja(ax, x, y, w, h=3.6):
    ax.add_patch(Rectangle((x, y - h / 2), w, h, color="#111111"))


def fechar(fig, n: int, arquivo: str, duracao: int, narracao: str, texto_tela: str, movimento: str):
    SAIDA.mkdir(exist_ok=True)
    nome = f"quadro_{n:02d}_{arquivo}.png"
    fig.savefig(SAIDA / nome, dpi=100)
    plt.close(fig)
    ROTEIRO.append(dict(n=n, arquivo=nome, duracao=duracao, narracao=narracao, texto_tela=texto_tela, movimento=movimento))


def main() -> list[Path]:
    res = pd.read_csv(RAIZ / "resultados" / "resultado_por_item.csv")
    met = json.loads((RAIZ / "resultados" / "metricas.json").read_text(encoding="utf-8"))
    acomp = json.loads((RAIZ / "resultados" / "acompanhamento_ia.json").read_text(encoding="utf-8"))
    cat = pd.read_csv(RAIZ / "dados" / "catalogo_produtos.csv")
    nomes = cat.set_index("id")["nome"].to_dict()
    produtos = [Produto(int(r.id), r.nome, r.categoria) for r in cat.itertuples()]
    reg = Registro(RAIZ / "resultados" / "historico_ia.jsonl")
    eventos = reg.eventos()
    sp, se = met["sugestoes_exibidas"], met["pareamento_sem_memoria"]

    # 01 abertura
    fig, ax = quadro(1, "", "", escuro=True)
    ax.add_patch(Rectangle((10, 40), 2, 30, color=P["dourado"]))
    txt(ax, 18, 46, "Leitor de notas fiscais", 52, "white", "bold")
    txt(ax, 18, 57, "Da descrição abreviada da nota ao custo atualizado,", 25, "#d9dee3")
    txt(ax, 18, 63, "com o trabalho da IA registrado e acompanhado.", 25, "#d9dee3")
    txt(ax, 18, 90, "Estudo de caso 2 de 5 · portfólio de módulos de dados e automação", 17, P["cinza"])
    txt(ax, 18, 96, "Dados 100% fictícios · testes automatizados · medição publicada", 17, P["cinza"])
    fechar(fig, 1, "abertura", 5, "Leitor de notas fiscais. Da descrição abreviada da nota ao custo atualizado, com o trabalho da IA registrado e acompanhado.",
           "Leitor de notas fiscais", "Título entra com fade; linha mel cresce ao lado.")

    # 02 principios
    fig, ax = quadro(2, "Antes de começar", "Quatro regras que valem para todo o módulo")
    regras = [("1", "A IA sugere,\na pessoa decide", "Nada é gravado sem a confirmação do operador.", P["azul"]),
              ("2", "Preço e custo\nnunca vêm da IA", "O valor é digitado a partir da nota. Campo monetário na resposta é descartado.", P["mel"]),
              ("3", "Dúvida não vira\npalpite", "Abaixo do limite de confiança ou em empate: sem pré-preenchimento.", P["vermelho"]),
              ("4", "Tudo fica\nregistrado", "Cada sugestão e cada decisão entram num histórico que não se altera em silêncio.", P["verde"])]
    for i, (num, tt, desc, cor) in enumerate(regras):
        x = 10 + i * 43.5
        caixa(ax, x, 38, 40, 52)
        ax.add_patch(Rectangle((x, 38), 40, 1.6, color=cor))
        txt(ax, x + 3, 49, num, 40, cor, "bold")
        txt(ax, x + 3, 63, tt, 21, P["tinta"], "bold", va="center", linespacing=1.3)
        txt(ax, x + 3, 80, "\n".join(_quebrar(desc, 30)), 14.5, P["texto_suave"], va="center", linespacing=1.45)
    txt(ax, 10, 95, "A regra 4 é detalhada nos quadros 12 a 15.", 17, P["texto_suave"], style="italic")
    fechar(fig, 2, "quatro_regras", 9, "Quatro regras valem para todo o módulo. A IA sugere e a pessoa decide. Preço e custo nunca vêm da IA. Dúvida não vira palpite. E tudo fica registrado.",
           "4 regras: sugere/decide · sem preço da IA · dúvida ≠ palpite · tudo registrado", "Cards entram um a um, 0,5 s de intervalo.")

    # 03 nota fiscal ficticia com tarjas
    fig, ax = quadro(3, "Etapa 1 · Entrada", "A nota chega — com os dados sensíveis tarjados")
    caixa(ax, 10, 33, 110, 63, ec=P["cinza"])
    txt(ax, 14, 39, "DOCUMENTO AUXILIAR · NOTA FISCAL ELETRÔNICA (exemplo fictício)", 14, P["texto_suave"], "bold")
    txt(ax, 14, 46, "Emitente: Distribuidora Alfa (fictícia)", 18)
    txt(ax, 14, 52, "CNPJ:", 16, P["texto_suave"]); tarja(ax, 30, 52, 34)
    txt(ax, 68, 52, "Data: 06/01/2026", 16, P["texto_suave"])
    txt(ax, 14, 58, "Chave de acesso:", 16, P["texto_suave"]); tarja(ax, 44, 58, 70)
    txt(ax, 14, 64, "Endereço:", 16, P["texto_suave"]); tarja(ax, 33, 64, 50)
    ax.plot([14, 116], [68, 68], color=P["grade"], lw=2)
    for k, (d, q) in enumerate([("REFRI COLA ZERO 200ML VD", "FD C/12"), ("AGUA MIN S/ GAS 500ML PET", "FD C/12"), ("IOGURTE NAT 170G COPO", "FD C/12")]):
        y = 73 + k * 6
        txt(ax, 14, y, d, 15); txt(ax, 82, y, q, 15, P["texto_suave"])
        txt(ax, 104, y, "Valor:", 14, P["texto_suave"]); tarja(ax, 112, y, 6, 3)
    for i, (t, cor) in enumerate([("CNPJ, chave de acesso, endereço e valores", P["vermelho"]), ("viram tarja preta opaca", P["vermelho"])]):
        txt(ax, 130, 42 + i * 6, t, 19, cor, "bold")
    caixa(ax, 128, 56, 54, 40, fc="#FAFAFB")
    txt(ax, 132, 62, "Como a tarja é feita", 17, P["tinta"], "bold")
    txt(ax, 132, 76, "• retângulo opaco (desfoque\n  pode ser revertido)\n• metadados da imagem removidos\n• conferência visual antes de\n  publicar", 14.5, P["texto_suave"], va="center", linespacing=1.55)
    fechar(fig, 3, "nota_com_tarjas", 8, "A nota chega. Nesta demonstração ela é fictícia. Em capturas reais, CNPJ, chave de acesso, endereço e valores recebem tarja preta opaca, e os metadados da imagem são removidos.",
           "Dados sensíveis tarjados", "Tarjas pretas aparecem uma a uma sobre os campos.")

    # 04 normalizacao
    desc = "REFRI COLA ZERO 200ML VD"
    toks = tokens_expandidos(desc); tam = extrair_tamanho(desc)
    fig, ax = quadro(4, "Etapa 2 · Leitura", "A descrição abreviada vira palavras comparáveis")
    caixa(ax, 10, 36, 172, 14, fc="#FAFAFB"); txt(ax, 14, 43, "Na nota:", 17, P["texto_suave"]); txt(ax, 42, 43, desc, 26, P["tinta"], "bold", family="DejaVu Sans Mono")
    txt(ax, 96, 58, "▼  expande abreviaturas do comércio, ignora acentos e caixa", 17, P["mel"], "bold", ha="center")
    caixa(ax, 10, 64, 172, 14, fc=P["mel_claro"], ec="none"); txt(ax, 14, 71, "Lido:", 17, P["texto_suave"]); txt(ax, 42, 71, " ".join(toks), 26, P["tinta"], "bold")
    fator = extrair_fator_caixa("IOGURTE NAT 170G COPO C/12")
    for i, (t, v) in enumerate([("Tamanho", f"{tam[0]:g} {tam[1]}" if tam else "—"), ("Embalagem", "vidro"), ("Palavras-chave", "refrigerante · cola · zero")]):
        x = 10 + i * 58
        caixa(ax, x, 84, 54, 11); txt(ax, x + 3, 88, t, 14, P["texto_suave"]); txt(ax, x + 3, 92, v, 19, P["tinta"], "bold")
    fechar(fig, 4, "leitura_da_descricao", 8, "A descrição vem abreviada e em maiúsculas. O sistema expande as abreviaturas, ignora acentos e extrai tamanho e embalagem, para poder comparar com o cadastro.",
           "REFRI COLA ZERO 200ML VD → refrigerante cola zero 200 ml vidro", "Seta desce; texto lido aparece letra a letra.")

    # 05 candidatos
    cand = sugerir(desc, produtos, 3)
    fig, ax = quadro(5, "Etapa 3 · Pareamento", "O cadastro é pontuado — o melhor vem primeiro")
    for k, (p, sc) in enumerate(cand):
        y = 42 + k * 17
        caixa(ax, 10, y - 6, 172, 13, fc="#FAFAFB" if k else P["mel_claro"], ec="none")
        txt(ax, 14, y, f"{k + 1}º", 24, P["mel"] if k == 0 else P["cinza"], "bold")
        txt(ax, 30, y, p.nome, 22, P["tinta"], "bold" if k == 0 else "normal")
        ax.add_patch(Rectangle((120, y - 1.6), 40, 3.2, color=P["grade"])); ax.add_patch(Rectangle((120, y - 1.6), 40 * sc, 3.2, color=P["verde"] if k == 0 else P["cinza"]))
        txt(ax, 165, y, f"{sc:.2f}".replace(".", ","), 22, P["tinta"], "bold")
    caixa(ax, 10, 83, 172, 13, fc="white")
    txt(ax, 14, 89.5, f"Sem memória do fornecedor, o item certo é o 1º em {pcts(se['top1'])} dos casos e está entre os 3 primeiros em {pcts(se['top3'], 0)}.", 19, P["tinta"], "bold")
    fechar(fig, 5, "candidatos_e_pontuacao", 9, f"O sistema pontua cada produto do cadastro. Sem usar memória, o item certo aparece em primeiro lugar em {pcts(se['top1'])} dos casos, e entre os três primeiros em todos os casos medidos.",
           f"1º lugar: {pcts(se['top1'])} · Top 3: {pcts(se['top3'], 0)} (dados sintéticos)", "Barras de pontuação crescem da esquerda para a direita.")

    # 06 memoria
    fig, ax = quadro(6, "Etapa 4 · Memória do fornecedor", "O que o operador confirma uma vez, o sistema lembra")
    caixa(ax, 10, 36, 82, 52); caixa(ax, 100, 36, 82, 52, ec=P["verde"], lw=3)
    txt(ax, 14, 42, "1ª vez · Distribuidora Alfa", 18, P["texto_suave"], "bold")
    txt(ax, 14, 52, "REFR 2L PET", 24, P["tinta"], "bold", family="DejaVu Sans Mono")
    txt(ax, 14, 62, "Operador escolhe o produto\ne confirma.", 18, P["tinta"], va="center", linespacing=1.4)
    pill(ax, 14, 78, 34, "Confirmado pelo operador", P["azul"], size=12.5)
    txt(ax, 104, 42, "Próximas notas · mesmo fornecedor", 18, P["texto_suave"], "bold")
    txt(ax, 104, 52, "REFR 2L PET", 24, P["tinta"], "bold", family="DejaVu Sans Mono")
    txt(ax, 104, 62, "Já chega pré-preenchido,\ncom a origem informada.", 18, P["tinta"], va="center", linespacing=1.4)
    pill(ax, 104, 78, 38, "Origem: memória do fornecedor", P["verde"], size=12.5)
    txt(ax, 96, 62, "→", 44, P["mel"], "bold", ha="center")
    txt(ax, 10, 95, f"Na simulação, {pcts(sp['por_memoria'], 0)} dos itens vieram da memória e {pcts(sp['por_pareamento'], 0)} do pareamento.  Mas memória também erra — veja o quadro 12.", 17, P["texto_suave"])
    fechar(fig, 6, "memoria_do_fornecedor", 8, "O que o operador confirma uma vez, o sistema lembra. Nas próximas notas do mesmo fornecedor, o item já chega pré-preenchido, com a origem informada. Mas memória também erra, e isso aparece no histórico.",
           "Origem: memória do fornecedor", "Cards lado a lado; seta verde pisca uma vez.")

    # 07 empate
    amb = res[res["origem"] == "ambigua"].iloc[0]
    opcs = sugerir(str(amb["descricao_nota"]), produtos, 3)
    fig, ax = quadro(7, "Etapa 5 · Dúvida", "Empate? O sistema não escolhe — a pessoa escolhe")
    caixa(ax, 10, 34, 172, 14, fc="#FAFAFB"); txt(ax, 14, 41, str(amb["descricao_nota"]), 26, P["tinta"], "bold", family="DejaVu Sans Mono")
    txt(ax, 150, 41, f"{opcs[0][1]:.2f} × {opcs[1][1]:.2f}".replace(".", ","), 22, P["vermelho"], "bold", ha="center")
    for k, (p, sc) in enumerate(opcs[:3]):
        y = 58 + k * 11
        caixa(ax, 30, y - 4.5, 120, 9, fc=CARD, ec=P["azul"], lw=2); txt(ax, 34, y, p.nome, 20); txt(ax, 146, y, f"{sc:.2f}".replace(".", ","), 18, P["texto_suave"], ha="right")
    pill(ax, 156, 70, 26, "Operador escolhe", P["azul"], h=6)
    txt(ax, 10, 95, f"Regra de empate: {pcts(sp['ambigua_mostra_opcoes'], 0)} dos itens ficam sem pré-preenchimento. Em troca, sugestões erradas caíram de ~3,5% para {pcts(met['itens_pre_preenchidos_corretamente']['sugestoes_erradas_segunda_metade'], 1)}.", 17, P["texto_suave"])
    fechar(fig, 7, "regra_de_empate", 9, f"Quando dois candidatos empatam, o sistema não escolhe. Mostra as opções e a pessoa decide. O custo dessa regra: {pcts(sp['ambigua_mostra_opcoes'], 0)} dos itens perdem o pré-preenchimento. O ganho: sugestões erradas caem de cerca de três e meio por cento para quase zero.",
           "Empate → operador escolhe", "Três opções entram; a pílula azul pulsa.")

    # 08 fator de caixa
    fig, ax = quadro(8, "Etapa 6 · Embalagem", "Fardo com 12 não é produto de R$ 33,60")
    caixa(ax, 10, 36, 84, 40); caixa(ax, 98, 36, 84, 40, ec=P["verde"], lw=3)
    txt(ax, 14, 42, "Na nota (fictícia)", 17, P["texto_suave"], "bold"); txt(ax, 14, 52, "IOGURTE NAT 170G COPO C/12", 20, P["tinta"], "bold", family="DejaVu Sans Mono")
    txt(ax, 14, 62, "Unidade da nota: FD (fardo)", 18); txt(ax, 14, 69, f"Valor do fardo: {brl(FARDO)}", 18)
    txt(ax, 102, 42, "No cadastro (unidade de venda)", 17, P["texto_suave"], "bold"); txt(ax, 102, 52, f"Fator lido: {fator}×", 22, P["verde"], "bold")
    txt(ax, 102, 62, f"{brl(FARDO)} ÷ {FATOR_EX} = {brl(custo_unitario(FARDO, FATOR_EX))} por copo", 20, P["tinta"], "bold")
    txt(ax, 102, 69, "Sem dica na descrição? O operador informa\numa vez e o sistema lembra.", 15, P["texto_suave"], va="center", linespacing=1.4)
    fc = met["fator_de_caixa"]
    txt(ax, 10, 88, f"Medição: fator lido corretamente em {fc['extracao_correta']*100:.0f}% dos {fc['com_dica_na_descricao']} itens com dica na descrição (de {fc['itens_com_caixa_ou_fardo']} itens em caixa ou fardo).", 17, P["texto_suave"])
    txt(ax, 10, 94, "Os 172 restantes não trazem dica: dependem do operador na primeira vez.", 17, P["texto_suave"])
    fechar(fig, 8, "fator_de_caixa", 8, "Um fardo com doze não é um produto de trinta e três e sessenta. O sistema lê o fator na descrição, divide o valor do fardo e chega a dois e oitenta por copo. Quando não há dica na descrição, o operador informa uma vez e o sistema lembra.",
           "R$ 33,60 ÷ 12 = R$ 2,80", "Divisão aparece com realce sobre o resultado.")

    # 09 custo
    regra = RegraCategoria("Laticínios (fictícia)", Decimal("0.35"), Decimal("0.28"), Decimal("0.06"))
    c_ant, c_novo = CUSTO_ANTERIOR_EX, custo_unitario(FARDO, FATOR_EX)
    ok = propor("Iogurte Natural 170g", c_ant, c_novo, PRECO_ATUAL_EX, regra)
    erro = propor("Iogurte Natural 170g", c_ant, custo_unitario(FARDO, 1), PRECO_ATUAL_EX, regra)
    fig, ax = quadro(9, "Etapa 7 · Custo", "O custo é atualizado — e o erro de embalagem é barrado")
    caixa(ax, 10, 36, 84, 50, ec=P["verde"], lw=3); caixa(ax, 98, 36, 84, 50, ec=P["vermelho"], lw=3)
    txt(ax, 14, 42, "Fator correto (12)", 20, P["verde"], "bold"); txt(ax, 14, 52, f"Custo anterior  {brl(ok.custo_anterior)}", 19); txt(ax, 14, 59, f"Custo novo         {brl(ok.custo_novo)}", 19, P["tinta"], "bold")
    txt(ax, 14, 66, f"Variação             {ok.variacao_custo * 100:+.1f}%".replace(".", ","), 19); pill(ax, 14, 77, 30, "Custo aceito", P["verde"], size=14)
    txt(ax, 102, 42, "Fator errado (1×, esqueceu a caixa)", 20, P["vermelho"], "bold"); txt(ax, 102, 52, f"Custo anterior  {brl(erro.custo_anterior)}", 19); txt(ax, 102, 59, f"Custo novo         {brl(erro.custo_novo)}", 19, P["tinta"], "bold")
    txt(ax, 102, 66, f"Variação             {erro.variacao_custo * 100:+,.0f}%".replace(",", "."), 19, P["vermelho"], "bold"); pill(ax, 102, 77, 56, "Revisar custo · preço não é calculado", P["vermelho"], size=13)
    txt(ax, 10, 94, "Regra: variação de custo acima de 40% (para cima ou para baixo) bloqueia a proposta de preço até alguém conferir a embalagem.", 16.5, P["texto_suave"])
    fechar(fig, 9, "custo_vigente_e_bloqueio", 10, "O custo novo vem do valor digitado pelo operador, dividido pelo fator da embalagem. Se a variação passa de quarenta por cento, o sistema bloqueia a proposta de preço e pede conferência da embalagem.",
           "Variação > 40% → revisar custo", "Painel da direita treme levemente ao exibir o bloqueio.")

    # 10 preco
    fig, ax = quadro(10, "Etapa 8 · Preço", "O preço é proposto — quem aplica é o operador")
    caixa(ax, 10, 36, 172, 46)
    txt(ax, 14, 43, "Iogurte Natural 170g · Laticínios (regra fictícia: meta 35%, mínimo 28%, taxas 6%)", 17, P["texto_suave"], "bold")
    cols = [("Preço atual", brl(ok.preco_atual), P["tinta"]), ("Margem atual", pcts(float(ok.margem_atual)), P["tinta"]), ("Preço sugerido", brl(ok.preco_sugerido), P["mel"]), ("Margem com sugerido", pcts(float(ok.margem_com_sugerido)), P["verde"])]
    for i, (a, b, c) in enumerate(cols):
        x = 14 + i * 42
        txt(ax, x, 53, a, 14, P["texto_suave"]); txt(ax, x, 62, b, 28, c, "bold")
    pill(ax, 14, 74, 46, {"manter": "Status: manter", "acompanhar": "Status: acompanhar", "reajustar": "Status: reajustar", "revisar_custo": "Status: revisar custo"}[ok.status], P["azul"], size=14)
    txt(ax, 64, 74, ok.motivo.replace(".", ",").rstrip(",")+".", 15, P["texto_suave"])
    pill(ax, 130, 90, 24, "Aplicar preço", P["verde"], h=6, size=16); pill(ax, 158, 90, 24, "Manter atual", P["cinza"], h=6, size=16)
    txt(ax, 10, 90, "Nada é alterado até o clique.", 17, P["tinta"], "bold")
    fechar(fig, 10, "proposta_de_preco", 9, "Com o custo novo, o sistema propõe um preço para atingir a meta de margem e mostra o motivo. Nada é alterado até o operador decidir: aplicar o preço sugerido ou manter o atual.",
           "Sugerido · Aplicar · Manter", "Cursor passa sobre 'Aplicar preço' sem clicar.")

    # 11 medicao
    fig, ax = quadro(11, "Resultado medido", "O que a simulação mediu — e o que ela não mede")
    ks = [(pcts(se["top1"]), "item certo em 1º lugar", "pareamento sem memória"), (pcts(sp["precisao"]), "precisão das sugestões exibidas", "regra de empate ativa"),
          (pcts(sp["cobertura"]), "itens com sugestão exibida", "o restante vai para o operador"), (pcts(met["fator_de_caixa"]["extracao_correta"], 0), "fator de caixa lido certo", "só itens com dica na descrição")]
    for i, (v, a, b) in enumerate(ks):
        x = 10 + i * 43.5
        caixa(ax, x, 36, 40, 34); txt(ax, x + 3, 48, v, 34, P["mel"], "bold"); txt(ax, x + 3, 58, a, 15, P["tinta"], "bold"); txt(ax, x + 3, 64, b, 12.5, P["texto_suave"])
    caixa(ax, 10, 76, 172, 20, fc="#fff6f0", ec=P["mel"])
    txt(ax, 14, 82, "Não medido aqui:", 17, P["mel"], "bold")
    txt(ax, 14, 90, "leitura de foto/PDF da nota (OCR) · desempenho em notas reais · tempo economizado pelo operador.\nOs números valem para 120 notas sintéticas (1.175 itens), gerados com semente fixa.", 15.5, P["tinta"], va="center", linespacing=1.5)
    fechar(fig, 11, "resultado_medido", 10, f"O que a simulação mediu. Item certo em primeiro lugar em {pcts(se['top1'])}. Precisão das sugestões exibidas, {pcts(sp['precisao'])}. Cobertura, {pcts(sp['cobertura'])}. E o que não foi medido: leitura de foto da nota, desempenho em notas reais e tempo economizado.",
           "Medido × não medido", "KPIs entram da esquerda para a direita; quadro laranja por último.")

    # 12 historia de um item (a correcao)
    corr = next(e for e in eventos if e["decisao_humana"] == "corrigiu")
    vizinho = [e for e in eventos if e["fornecedor"] == corr["fornecedor"] and e["descricao_nota"] == corr["descricao_nota"] and e["seq"] < corr["seq"]]
    fig, ax = quadro(12, "Acompanhamento · 1 de 4", "A história de um item: quando a memória errou")
    passos = [("Sugestão", f"origem: {corr['origem']} · pontuação {corr['score']:.2f}".replace(".", ","), f"Proposto: {nomes[corr['produto_proposto']]}", P["azul"]),
              ("Decisão humana", "operador compara com a nota e corrige", f"Final: {nomes[corr['produto_final']]}", P["mel"]),
              ("Registro", f"evento nº {corr['seq']} · hash …{corr['hash'][-8:]}", "ligado ao evento anterior por hash", P["verde"]),
              ("Acompanhamento", "entra na taxa de correção do mês", f"{corr['data'][:7]}: 1 correção em {next(m['exibidas'] for m in acomp['por_mes'] if m['mes'] == corr['data'][:7])} sugestões", P["cinza"])]
    ax.plot([22, 170], [60, 60], color=P["grade"], lw=4, zorder=0)
    for i, (t, l1, l2, cor) in enumerate(passos):
        x = 10 + i * 43.5
        ax.add_patch(plt.Circle((x + 12, 60), 3.2, color=cor, zorder=2)); txt(ax, x + 12, 60, str(i + 1), 17, "white", "bold", ha="center")
        txt(ax, x + 12, 50, t, 19, P["tinta"], "bold", ha="center")
        caixa(ax, x, 68, 40, 24); txt(ax, x + 2, 74, "\n".join(_quebrar(l1, 27)), 12.5, P["texto_suave"], va="center", linespacing=1.4); txt(ax, x + 2, 85, "\n".join(_quebrar(l2, 27)), 12.5, P["tinta"], "bold", va="center", linespacing=1.4)
    txt(ax, 10, 34, f"Nota {corr['nota']} · {corr['fornecedor']} · {corr['data']} · “{corr['descricao_nota']}” (descrição ambígua: 2 litros de cola ou de guaraná)", 16.5, P["texto_suave"])
    txt(ax, 10, 41, "Sem registro, esse erro viraria um custo trocado de produto sem rastro. Com registro, dá para ver, medir e corrigir a regra.", 16.5, P["tinta"], "bold")
    fechar(fig, 12, "historia_de_um_item", 10, "Esta é a história de um item. A memória do fornecedor sugeriu cola, mas a descrição era ambígua. O operador comparou com a nota e corrigiu para guaraná. Cada passo ficou registrado, ligado ao anterior por um código de verificação.",
           "Sugestão → Decisão → Registro → Acompanhamento", "Linha do tempo avança passo a passo; o passo 2 pisca em laranja.")

    # 13 registro
    fig, ax = quadro(13, "Acompanhamento · 2 de 4", "O registro: cada decisão ligada à anterior")
    trecho = [e for e in eventos if e["seq"] in range(corr["seq"] - 3, corr["seq"] + 3)]
    cab = [("nº", 10), ("data", 22), ("descrição na nota", 46), ("origem", 98), ("sugerido → final", 120), ("decisão", 150), ("hash (início)", 168)]
    for t, x in cab:
        txt(ax, x, 36, t, 13, P["texto_suave"], "bold")
    for k, e in enumerate(trecho):
        y = 45 + k * 8.4; dest = e["decisao_humana"] == "corrigiu"
        caixa(ax, 8, y - 4, 178, 8, fc=P["mel_claro"] if dest else "#FAFAFB", ec="none", r=0.6)
        sug = nomes.get(e["produto_proposto"], "—").split(" ")[:3]; fin = nomes.get(e["produto_final"], "—").split(" ")[:3]
        for (t, x) in zip([str(e["seq"]), e["data"], e["descricao_nota"][:30], e["origem"], f"{e['produto_proposto'] or '—'} → {e['produto_final'] or '—'}", e["decisao_humana"], e["hash"][:8]], [10, 22, 46, 98, 120, 150, 168]):
            txt(ax, x, y, t, 13.5, P["vermelho"] if (dest and t == "corrigiu") else P["tinta"], "bold" if dest else "normal", family="DejaVu Sans Mono" if x in (168,) else "DejaVu Sans")
    txt(ax, 10, 96, "Cada linha guarda o hash da anterior: mudar uma linha antiga muda todos os hashes seguintes. Valores em R$ não fazem parte do registro.", 14, P["texto_suave"])
    fechar(fig, 13, "registro_encadeado", 9, "O registro guarda, para cada item: a data, a descrição na nota, a origem da sugestão, o produto proposto, a decisão humana e um código de verificação ligado ao evento anterior. Valores em reais não entram no registro da IA.",
           "Registro encadeado por hash", "Linha corrigida em destaque; zoom lento na coluna 'decisão'.")

    # 14 painel mensal
    fig, ax = quadro(14, "Acompanhamento · 3 de 4", "O painel mensal: quanto a IA acerta e quando preciso agir")
    a_ = fig.add_axes([0.07, 0.27, 0.50, 0.40]); a_.set_facecolor(FUNDO)
    meses = [m["mes"][5:] for m in acomp["por_mes"]]; taxas = [m["taxa_correcao"] * 100 for m in acomp["por_mes"]]
    a_.bar(meses, taxas, color=P["azul"], width=0.6); a_.axhline(acomp["limite_correcao_mensal"] * 100, color=P["vermelho"], lw=2, ls="--")
    a_.text(len(meses) - 0.5, acomp["limite_correcao_mensal"] * 100 + 0.12, "limite de alerta: 3%", color=P["vermelho"], fontsize=15, ha="right", fontweight="bold")
    a_.set_ylim(0, 4); a_.set_yticks([0, 1, 2, 3, 4]); a_.set_yticklabels(["0%", "1%", "2%", "3%", "4%"]); a_.set_ylabel("sugestões corrigidas", fontsize=15); a_.set_xlabel("mês de 2026", fontsize=15); a_.tick_params(labelsize=14)
    a_.spines[["top", "right"]].set_visible(False)
    d = acomp["decisoes"]
    caixa(ax, 118, 36, 64, 52)
    txt(ax, 122, 42, "Decisões do operador", 18, P["tinta"], "bold")
    for i, (lab, k, cor) in enumerate([("confirmou a sugestão", "confirmou", P["verde"]), ("escolheu entre opções (empate)", "escolheu", P["azul"]), ("cadastrou item novo", "cadastrou_novo", P["mel"]), ("corrigiu a sugestão", "corrigiu", P["vermelho"])]):
        y = 51 + i * 8.5; txt(ax, 122, y, f"{d[k]:,}".replace(",", "."), 22, cor, "bold"); txt(ax, 142, y, lab, 14.5, P["texto_suave"])
    txt(ax, 122, 84, f"Total: {acomp['eventos']:,} itens".replace(",", "."), 15, P["tinta"], "bold")
    txt(ax, 10, 96, f"Em 8 meses simulados: {len(acomp['meses_com_alerta'])} alertas. Num mês acima de 3% de correção, o painel marca o mês e a regra é revisada.", 16, P["texto_suave"])
    fechar(fig, 14, "painel_mensal", 10, f"O painel mensal mostra quanto das sugestões foi corrigido. O limite de alerta é três por cento. Nos oito meses simulados, {d['corrigiu']} correção em {acomp['eventos']:,} itens, nenhum alerta. Se um mês passar do limite, a regra é revisada.".replace(",", "."),
           "Taxa de correção por mês · limite 3%", "Barras sobem; linha vermelha tracejada aparece por último.")

    # 15 verificacao de integridade
    tmp = Path(tempfile.mkdtemp())
    try:
        copia = tmp / "h.jsonl"; shutil.copy(RAIZ / "resultados" / "historico_ia.jsonl", copia)
        r2 = Registro(copia); antes = r2.verificar_cadeia()
        linhas = copia.read_text(encoding="utf-8").splitlines(); e = json.loads(linhas[2]); e["decisao_humana"] = "corrigiu"
        linhas[2] = json.dumps(e, ensure_ascii=False, sort_keys=True); copia.write_text("\n".join(linhas) + "\n", encoding="utf-8")
        depois = r2.verificar_cadeia()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    fig, ax = quadro(15, "Acompanhamento · 4 de 4", "Alterar o passado deixa rastro")
    caixa(ax, 10, 36, 84, 48, ec=P["verde"], lw=3); caixa(ax, 98, 36, 84, 48, ec=P["vermelho"], lw=3)
    txt(ax, 14, 43, "Registro original", 20, P["verde"], "bold"); txt(ax, 14, 55, f"{len(eventos):,} eventos".replace(",", "."), 30, P["tinta"], "bold"); txt(ax, 14, 66, f"verificação: {'cadeia íntegra' if antes[0] else 'FALHA'}", 20, P["verde"], "bold")
    txt(ax, 14, 76, f"hash final …{acomp['hash_final'][-12:]}", 14, P["texto_suave"], family="DejaVu Sans Mono")
    txt(ax, 102, 43, "Uma decisão antiga foi editada na mão", 20, P["vermelho"], "bold"); txt(ax, 102, 55, "evento nº 3 alterado", 30, P["tinta"], "bold")
    txt(ax, 102, 66, f"verificação: quebra no evento nº {depois[1]}" if not depois[0] else "verificação: não detectou", 20, P["vermelho"], "bold")
    txt(ax, 102, 76, "(teste feito sobre uma cópia do registro)", 14, P["texto_suave"])
    txt(ax, 10, 92, "O hash detecta alteração, mas não impede nem prova autoria. Para valor legal, é preciso assinatura digital e validação do contador/jurídico.", 16, P["texto_suave"])
    fechar(fig, 15, "verificacao_de_integridade", 9, "Se alguém editar uma decisão antiga, a verificação de integridade aponta exatamente em qual evento a cadeia quebrou. Isso torna alteração silenciosa detectável. Não é assinatura digital, e para valor legal é preciso validar com o contador e o jurídico.",
           f"Cadeia íntegra → quebra no evento nº {depois[1]}", "Painel direito entra em vermelho; cadeia da esquerda permanece verde.")

    # 16 fechamento
    fig, ax = quadro(16, "Para fechar", "O que este módulo é — e o que ainda não é")
    caixa(ax, 10, 36, 84, 52, ec=P["verde"], lw=2.5); caixa(ax, 98, 36, 84, 52, ec=P["mel"], lw=2.5)
    txt(ax, 14, 43, "Entrega", 21, P["verde"], "bold")
    txt(ax, 14, 65, "• Pareamento, memória e regra de empate\n• Fator de caixa e bloqueio de custo atípico\n• Proposta de preço com decisão humana\n• 26 testes automatizados\n• Registro encadeado e painel mensal", 16, P["tinta"], va="center", linespacing=1.7)
    txt(ax, 102, 43, "Limites (publicados)", 21, P["mel"], "bold")
    txt(ax, 102, 65, "• Dados sintéticos; decisões humanas simuladas\n• Sem leitura de foto/PDF (OCR) neste módulo\n• Modelo de IA não é chamado: só o contrato\n   e as proteções que ele precisa cumprir\n• Hash não é assinatura digital", 16, P["tinta"], va="center", linespacing=1.7)
    txt(ax, 10, 96, "Medir antes de afirmar. Publicar também o que deu errado.", 22, P["tinta"], "bold")
    fechar(fig, 16, "entrega_e_limites", 9, "O que o módulo entrega e o que ele ainda não é. Entrega: pareamento, memória, regra de empate, fator de caixa, proposta de preço com decisão humana, testes e registro encadeado. Limites: dados sintéticos, sem leitura de foto da nota e sem chamada real a um modelo. Medir antes de afirmar, e publicar também o que deu errado.",
           "Medir antes de afirmar.", "Dois painéis entram em sequência; frase final permanece.")

    for origem, destino in (("quadro_13_registro_encadeado.png", "registro_encadeado.png"), ("quadro_14_painel_mensal.png", "painel_mensal_da_ia.png")):
        shutil.copy(SAIDA / origem, RAIZ / "imagens" / destino)  # entram no README e no site
    _escrever_roteiro()
    return sorted(SAIDA.glob("quadro_*.png"))


def _quebrar(t: str, largura: int) -> list[str]:
    linhas, atual = [], ""
    for p in t.split():
        if len(atual) + len(p) + 1 > largura and atual:
            linhas.append(atual); atual = p
        else:
            atual = f"{atual} {p}".strip()
    return linhas + ([atual] if atual else [])


def _escrever_roteiro() -> None:
    tot = sum(q["duracao"] for q in ROTEIRO)
    L = ["# Roteiro dos quadros: leitor de notas fiscais", "",
         f"{len(ROTEIRO)} quadros PNG 1920×1080 (16:9) · duração sugerida total: {tot} s.",
         "Todos os dados são fictícios. Para montar o vídeo, use cada PNG como cena, na ordem, com a duração, o movimento e a narração abaixo.", "",
         "## Instruções para a ferramenta de vídeo", "",
         "- Anexe o PNG como quadro inicial e **não permita redesenhar texto, números, tabelas ou tarjas**: mantenha a imagem exatamente como está.",
         "- Movimento só de câmera virtual (zoom ou pan de 3% a 6%) e fades curtos. Sem pessoas, rostos, mãos ou logotipos adicionados.",
         "- Os quadros já têm a faixa “Dados fictícios para demonstração”; não a cubra.",
         "- Narração em português do Brasil, ritmo calmo; legendas queimadas com o texto da coluna “Texto na tela”.", "",
         "| Quadro | Arquivo | Duração | Texto na tela | Movimento |", "|---|---|---|---|---|"]
    for q in ROTEIRO:
        L.append(f"| {q['n']:02d} | `{q['arquivo']}` | {q['duracao']} s | {q['texto_tela']} | {q['movimento']} |")
    L += ["", "## Narração (por quadro)", ""]
    for q in ROTEIRO:
        L += [f"**Quadro {q['n']:02d}.** {q['narracao']}", ""]
    L += ["## Narração completa, em um bloco", "", " ".join(q["narracao"] for q in ROTEIRO), ""]
    (RAIZ / "quadros" / "roteiro_quadros.md").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    for c in main():
        print(c.name)
