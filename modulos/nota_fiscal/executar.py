"""Modulo 2: leitura de nota fiscal e pareamento dos itens com o cadastro.

Gera notas SINTETICAS (fornecedores e marcas ficticios), simula a rotina do operador
(confirmar ou corrigir cada item) e mede:
  * acerto do pareamento deterministico (top-1 e top-3);
  * cobertura e precisao das sugestoes exibidas (limite de pontuacao + memoria por fornecedor);
  * curva de aprendizado: quanto da nota chega pre-preenchida corretamente ao longo do tempo;
  * deteccao de itens novos (que NAO devem receber sugestao).

Uso:  python executar.py
"""
from __future__ import annotations

import random
import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ.parents[1]))
sys.path.insert(0, str(RAIZ))
from comum.estilo import PALETA, aplicar_estilo, gravar_json, pct, salvar_figura  # noqa: E402
from pareamento import MemoriaFornecedor, Produto, extrair_fator_caixa, sugerir  # noqa: E402

SEMENTE = 4242
LIMIAR_SUGESTAO = 0.55
N_NOTAS = 120

# (categoria, nome do cadastro). Marcas ficticias: Doce Vale, Campo Bom, Serra Azul.
CATALOGO = [
    ("Bebidas", "Refrigerante Cola Zero 200ml vidro"), ("Bebidas", "Refrigerante Cola 350ml lata"), ("Bebidas", "Refrigerante Cola 2l pet"),
    ("Bebidas", "Refrigerante Guaraná 350ml lata"), ("Bebidas", "Refrigerante Guaraná 2l pet"), ("Bebidas", "Suco de Laranja Serra Azul 1l caixa"),
    ("Bebidas", "Água Mineral sem Gás 500ml pet"), ("Bebidas", "Água Mineral com Gás 500ml pet"), ("Bebidas", "Café Torrado Moído Campo Bom 500g pacote"),
    ("Bebidas", "Achocolatado em Pó Doce Vale 400g"),
    ("Mercearia", "Farinha de Trigo Tipo 1 Campo Bom 1kg"), ("Mercearia", "Açúcar Refinado Doce Vale 1kg"), ("Mercearia", "Açúcar Cristal 5kg"),
    ("Mercearia", "Sal Refinado 1kg"), ("Mercearia", "Óleo de Soja 900ml pet"), ("Mercearia", "Leite Condensado Doce Vale 395g"),
    ("Mercearia", "Creme de Leite Serra Azul 200g"), ("Mercearia", "Chocolate em Pó 50% Cacau 200g"), ("Mercearia", "Fermento Biológico Seco 125g"),
    ("Mercearia", "Fermento Químico em Pó 100g"), ("Mercearia", "Margarina Cremosa com Sal 500g pote"), ("Mercearia", "Manteiga com Sal 200g"),
    ("Laticínios", "Leite Integral UHT Serra Azul 1l caixa"), ("Laticínios", "Leite Desnatado UHT Serra Azul 1l caixa"), ("Laticínios", "Iogurte Natural 170g copo"),
    ("Laticínios", "Requeijão Cremoso 200g"), ("Laticínios", "Queijo Minas Frescal 500g"), ("Laticínios", "Presunto Cozido Fatiado 200g"),
    ("Laticínios", "Queijo Mussarela Fatiado 200g"),
    ("Biscoitos", "Biscoito Cream Cracker Doce Vale 400g"), ("Biscoitos", "Biscoito Recheado Chocolate 120g"), ("Biscoitos", "Biscoito Maisena 350g"),
    ("Biscoitos", "Biscoito de Polvilho 100g"), ("Biscoitos", "Bolacha Água e Sal 400g"),
    ("Descartáveis", "Sacola Plástica Branca 40x50 pacote"), ("Descartáveis", "Copo Descartável 200ml pacote"), ("Descartáveis", "Guardanapo de Papel 1000 folhas pacote"),
]
# Itens que NAO estao no cadastro (devem ficar sem sugestao e virar cadastro novo ou despesa)
NOVOS = ["Granola Tradicional Campo Bom 800g", "Mel Puro 280g pote", "Geleia de Morango Doce Vale 320g", "Forma de Alumínio Retangular 30cm", "Luva Descartável Nitrílica caixa"]

# nome completo -> possiveis abreviaturas usadas pelos fornecedores
ABREV = {
    "refrigerante": ["REFRI", "REFR"], "guarana": ["GUAR"], "chocolate": ["CHOC"], "achocolatado": ["ACHOC"], "biscoito": ["BISC"],
    "recheado": ["RECH"], "mussarela": ["MUSS"], "presunto": ["PRES"], "fatiado": ["FAT"], "integral": ["INTEG"], "desnatado": ["DESN"],
    "cremoso": ["CREM"], "acucar": ["AC"], "vidro": ["VD"], "lata": ["LT"], "pacote": ["PCT"], "farinha": ["FAR"], "trigo": ["TRG"],
    "refinado": ["REF"], "margarina": ["MARG"], "manteiga": ["MANT"], "requeijao": ["REQ"], "condensado": ["COND"], "fermento": ["FERM"],
    "biologico": ["BIOL"], "quimico": ["QUIM"], "natural": ["NAT"], "mineral": ["MIN"], "laranja": ["LAR"],
}
FORNECEDORES = {  # nome ficticio: (probabilidade de abreviar, probabilidade de omitir palavra)
    "Distribuidora Alfa": (0.85, 0.20), "Atacado Beta": (0.55, 0.10), "Comercial Gama": (0.30, 0.05),
    "Laticinios Delta": (0.70, 0.15), "Embalagens Epsilon": (0.50, 0.10), "Mercantil Zeta": (0.90, 0.25),
}
UNIDADES_NOTA = ["UN", "CX", "FD", "PCT"]


def sem_acento(t: str) -> str:
    import unicodedata
    return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode("ascii")


def descricao_de_nota(nome: str, abrev: float, omite: float, rng: random.Random, fator: int | None) -> str:
    """Gera a descricao como apareceria numa nota: maiuscula, abreviada, com palavras omitidas."""
    palavras = sem_acento(nome).lower().split()
    saida = []
    for i, p in enumerate(palavras):
        if p in ("de", "em", "do", "da", "e") and rng.random() < 0.8:
            continue
        if i > 0 and rng.random() < omite and not re.fullmatch(r"\d.*", p):
            continue
        if p in ABREV and rng.random() < abrev:
            p = rng.choice(ABREV[p])
        if p == "sem":
            p = "S/"
        if p == "com":
            p = "C/"
        saida.append(p.upper())
    texto = " ".join(saida)
    if fator and rng.random() < 0.7:
        texto += rng.choice([f" C/{fator}", f" {fator}X", f" CX{fator}"])
    return texto


def gerar_notas(rng: random.Random) -> tuple[pd.DataFrame, list[Produto]]:
    produtos = [Produto(i + 1, nome, cat) for i, (cat, nome) in enumerate(CATALOGO)]
    novos_ids = {nome: 1000 + i for i, nome in enumerate(NOVOS)}
    linhas = []
    data = pd.Timestamp("2026-01-05")
    for n in range(1, N_NOTAS + 1):
        forn = rng.choice(list(FORNECEDORES))
        abrev, omite = FORNECEDORES[forn]
        data += pd.Timedelta(days=rng.choice([1, 1, 2, 2, 3]))
        for _ in range(rng.randint(6, 14)):
            novo = rng.random() < 0.08
            if novo:
                nome = rng.choice(NOVOS)
                pid = novos_ids[nome]
            else:
                p = rng.choice(produtos)
                nome, pid = p.nome, p.id
            un = rng.choice(UNIDADES_NOTA)
            fator = rng.choice([6, 12, 24]) if un in ("CX", "FD") else 1
            desc = descricao_de_nota(nome, abrev, omite, rng, fator if fator > 1 else None)
            linhas.append({"nota": n, "data": data.date(), "fornecedor": forn, "descricao_nota": desc, "unidade_nota": un,
                           "unidades_por_embalagem_real": fator, "produto_id_verdadeiro": pid, "item_novo": novo})
    return pd.DataFrame(linhas), produtos


def simular_operador(notas: pd.DataFrame, produtos: list[Produto], bloquear_empate: bool = True) -> pd.DataFrame:
    """Para cada item, o sistema propoe; o 'operador' confirma ou corrige com a verdade conhecida e o sistema aprende."""
    memoria = MemoriaFornecedor()
    ids_catalogo = {p.id for p in produtos}
    visto_novo: set[int] = set()
    saida = []
    for _, it in notas.iterrows():
        verdade = int(it["produto_id_verdadeiro"])
        lembrado = memoria.consultar(it["fornecedor"], it["descricao_nota"])
        top = sugerir(it["descricao_nota"], produtos, 3)
        (p1, s1) = top[0]
        empate = len(top) > 1 and abs(s1 - top[1][1]) < 1e-9   # 1o e 2o candidatos com a mesma pontuacao: ambiguo
        if lembrado is not None:
            origem, proposto, score = "memoria", lembrado, 1.0
        elif s1 >= LIMIAR_SUGESTAO and empate and bloquear_empate:
            origem, proposto, score = "ambigua", None, s1      # nao pre-preenche: mostra as 3 opcoes para o operador escolher
        elif s1 >= LIMIAR_SUGESTAO:
            origem, proposto, score = "pareamento", p1.id, s1
        else:
            origem, proposto, score = "sem_sugestao", None, s1
        primeira_vez_novo = bool(it["item_novo"]) and verdade not in visto_novo
        if it["item_novo"]:
            visto_novo.add(verdade)
        fator = extrair_fator_caixa(it["descricao_nota"])
        saida.append({
            **it.to_dict(), "origem": origem, "produto_proposto": proposto, "score": round(score, 3), "score_pareamento": round(s1, 3),
            "acertou_top1": (top[0][0].id == verdade) if verdade in ids_catalogo else None,
            "acertou_top3": (verdade in [p.id for p, _ in top]) if verdade in ids_catalogo else None,
            "sugestao_exibida": proposto is not None, "sugestao_correta": proposto == verdade,
            "primeira_vez_novo": primeira_vez_novo, "empate_no_topo": empate,
            "fator_extraido": fator,
        })
        memoria.lembrar(it["fornecedor"], it["descricao_nota"], verdade)  # operador confirmou/criou
    return pd.DataFrame(saida)


def metricas(res: pd.DataFrame) -> dict:
    cat = res[~res["item_novo"]]
    exibidas = res[res["sugestao_exibida"]]
    novos_1a = res[res["primeira_vez_novo"]]
    com_fator = res[(res["unidades_por_embalagem_real"] > 1) & res["fator_extraido"].notna()]
    precisos = res[(res["unidades_por_embalagem_real"] > 1)]
    metade = len(res) // 2
    ini, fim = res.iloc[:metade], res.iloc[metade:]

    def pre_ok(df: pd.DataFrame) -> float:
        return float(df["sugestao_correta"].mean())

    def erradas(df: pd.DataFrame) -> float:
        return float((df["sugestao_exibida"] & ~df["sugestao_correta"]).mean())

    return {
        "notas": int(res["nota"].nunique()), "itens": int(len(res)), "itens_novos_cadastro": int(res["item_novo"].sum()),
        "pareamento_sem_memoria": {"top1": round(float(cat["acertou_top1"].astype(float).mean()), 4), "top3": round(float(cat["acertou_top3"].astype(float).mean()), 4)},
        "sugestoes_exibidas": {
            "cobertura": round(float(res["sugestao_exibida"].mean()), 4),
            "precisao": round(float(exibidas["sugestao_correta"].mean()), 4),
            "por_memoria": round(float((res["origem"] == "memoria").mean()), 4),
            "por_pareamento": round(float((res["origem"] == "pareamento").mean()), 4),
            "sem_sugestao": round(float((res["origem"] == "sem_sugestao").mean()), 4),
            "ambigua_mostra_opcoes": round(float((res["origem"] == "ambigua").mean()), 4),
        },
        "itens_pre_preenchidos_corretamente": {
            "primeira_metade_das_notas": round(pre_ok(ini), 4), "segunda_metade_das_notas": round(pre_ok(fim), 4),
            "sugestoes_erradas_primeira_metade": round(erradas(ini), 4), "sugestoes_erradas_segunda_metade": round(erradas(fim), 4),
        },
        "itens_novos_primeira_aparicao": {"quantidade": int(len(novos_1a)), "sem_sugestao_errada": round(float((~novos_1a["sugestao_exibida"]).mean()), 4)},
        "fator_de_caixa": {"itens_com_caixa_ou_fardo": int(len(precisos)), "com_dica_na_descricao": int(len(com_fator)),
                           "extracao_correta": round(float((com_fator["fator_extraido"] == com_fator["unidades_por_embalagem_real"]).mean()), 4) if len(com_fator) else None},
        "limiar_sugestao": LIMIAR_SUGESTAO,
        "regra_de_empate": {
            "regra": "Se o 1o e o 2o candidatos empatam na pontuacao, o item NAO vem pre-preenchido: o operador escolhe entre as opcoes.",
            "motivo": "Na primeira medicao a pontuacao saturava em 1,00 e todas as sugestoes erradas eram empates no topo; a pontuacao sozinha nao separava o certo do ambiguo.",
        },
        "como_medir": "O operador simulado confirma o item certo a cada linha; o sistema memoriza (fornecedor, descrição). Comparam-se as metades inicial e final.",
    }


def grafico_aprendizado(res: pd.DataFrame, m: dict, saida: Path) -> None:
    por_nota = res.groupby("nota").agg(ok=("sugestao_correta", "mean"), erro=("sugestao_exibida", "mean"), sem=("sugestao_exibida", lambda s: 1 - s.mean()))
    por_nota["erradas"] = res.assign(e=res["sugestao_exibida"] & ~res["sugestao_correta"]).groupby("nota")["e"].mean()
    suave = por_nota.rolling(10, min_periods=3).mean()
    fig, ax = plt.subplots(figsize=(11, 5.2))
    ax.plot(suave.index, suave["ok"] * 100, color=PALETA["verde"], lw=2.6, label="Itens que chegam pré-preenchidos corretamente")
    ax.plot(suave.index, suave["erradas"] * 100, color=PALETA["vermelho"], lw=2.2, label="Sugestões exibidas erradas (operador corrige)")
    ax.set_ylim(0, 100)
    ax.set_xlabel("Nota processada (ordem cronológica, média móvel de 10 notas)")
    ax.set_ylabel("% dos itens da nota")
    ini = m["itens_pre_preenchidos_corretamente"]
    ax.set_title(f"Curva de aprendizado: {pct(ini['primeira_metade_das_notas'], 0)} → {pct(ini['segunda_metade_das_notas'], 0)} dos itens já chegam certos")
    ax.grid(axis="y")
    ax.legend(loc="center right")
    salvar_figura(fig, saida)


def grafico_scores(res: pd.DataFrame, saida: Path) -> None:
    """Pontuacao do pareamento puro (sem memoria) para todos os itens: separa certos, errados e itens novos."""
    bins = np.linspace(0, 1, 21)
    certo = res[(~res["item_novo"]) & (res["acertou_top1"] == True)]  # noqa: E712
    errado = res[(~res["item_novo"]) & (res["acertou_top1"] == False)]  # noqa: E712
    novos = res[res["item_novo"]]
    fig, ax = plt.subplots(figsize=(11, 4.8))
    ax.hist(certo["score_pareamento"], bins=bins, color=PALETA["verde"], alpha=0.85, label="Pareamento certo")
    ax.hist(errado["score_pareamento"], bins=bins, color=PALETA["vermelho"], alpha=0.9, label="Pareamento errado")
    ax.hist(novos["score_pareamento"], bins=bins, color=PALETA["cinza"], alpha=0.8, label="Item novo (não existe no cadastro)")
    ax.axvline(LIMIAR_SUGESTAO, color=PALETA["tinta"], ls="--", lw=1.4)
    ax.text(LIMIAR_SUGESTAO + 0.01, ax.get_ylim()[1] * 0.92, f"limiar de sugestão = {LIMIAR_SUGESTAO}", fontsize=10)
    ax.set_title("Pontuação do pareamento: acima do limiar o item vem pré-preenchido")
    ax.set_xlabel("Pontuação do melhor candidato (pareamento puro, sem memória)")
    ax.set_ylabel("Itens")
    ax.grid(axis="y")
    ax.legend(loc="upper left")
    salvar_figura(fig, saida)


def main() -> dict:
    aplicar_estilo()
    rng = random.Random(SEMENTE)
    notas, produtos = gerar_notas(rng)
    dados = RAIZ / "dados"
    dados.mkdir(exist_ok=True)
    notas.drop(columns=["produto_id_verdadeiro"]).to_csv(dados / "itens_de_notas_sinteticas.csv", index=False)
    pd.DataFrame([{"id": p.id, "nome": p.nome, "categoria": p.categoria} for p in produtos]).to_csv(dados / "catalogo_produtos.csv", index=False)
    notas[["nota", "descricao_nota", "produto_id_verdadeiro", "item_novo"]].to_csv(dados / "gabarito_para_medicao.csv", index=False)

    res = simular_operador(notas, produtos)
    res.to_csv(RAIZ / "resultados" / "resultado_por_item.csv", index=False)
    m = metricas(res)
    sem_regra = metricas(simular_operador(notas, produtos, bloquear_empate=False))
    m["regra_de_empate"]["sem_a_regra"] = {"sugestoes_exibidas": sem_regra["sugestoes_exibidas"], "pre_preenchidos": sem_regra["itens_pre_preenchidos_corretamente"]}
    m["regra_de_empate"]["com_a_regra"] = {"sugestoes_exibidas": m["sugestoes_exibidas"], "pre_preenchidos": m["itens_pre_preenchidos_corretamente"]}
    grafico_aprendizado(res, m, RAIZ / "imagens" / "curva_de_aprendizado.png")
    grafico_scores(res, RAIZ / "imagens" / "distribuicao_pontuacao.png")
    gravar_json(RAIZ / "resultados" / "metricas.json", {"aviso": "Notas e fornecedores sintéticos (nomes fictícios); não representam documentos fiscais reais.", **m})
    return m


if __name__ == "__main__":
    m = main()
    print(f"Itens: {m['itens']} em {m['notas']} notas (novos: {m['itens_novos_cadastro']})")
    print(f"Pareamento sem memória: top1={pct(m['pareamento_sem_memoria']['top1'])} top3={pct(m['pareamento_sem_memoria']['top3'])}")
    s = m["sugestoes_exibidas"]
    print(f"Sugestões exibidas: cobertura={pct(s['cobertura'])} precisão={pct(s['precisao'])} (memória {pct(s['por_memoria'])}, pareamento {pct(s['por_pareamento'])})")
    a = m["itens_pre_preenchidos_corretamente"]
    print(f"Pré-preenchidos corretos: {pct(a['primeira_metade_das_notas'])} → {pct(a['segunda_metade_das_notas'])}; erradas: {pct(a['sugestoes_erradas_primeira_metade'])} → {pct(a['sugestoes_erradas_segunda_metade'])}")
    print(f"Novos sem sugestão errada: {pct(m['itens_novos_primeira_aparicao']['sem_sugestao_errada'])} de {m['itens_novos_primeira_aparicao']['quantidade']}")
    print(f"Fator de caixa: {m['fator_de_caixa']}")
