"""Modulo 3: atualizacao de custo e preco de venda a partir da nota fiscal.

Gera produtos, notas e choques de custo SINTETICOS (semente fixa), compara duas politicas de preco
durante 52 semanas e mede o efeito sobre a margem:

  A) revisao manual periodica (a cada 13 semanas, sem alerta);
  B) proposta a cada nota (precificacao.propor) com confirmacao do operador.

IMPORTANTE: o resultado depende de premissas de comportamento (listadas em PREMISSAS e gravadas em
resultados/metricas.json). Ele mostra COMO medir o beneficio; numeros reais exigem os dados da operacao.

Uso:  python executar.py
"""
from __future__ import annotations

import sys
from decimal import Decimal
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ.parents[1]))
sys.path.insert(0, str(RAIZ))
from comum.estilo import PALETA, aplicar_estilo, brl, gravar_json, pct, salvar_figura  # noqa: E402
from precificacao import RegraCategoria, margem_real, preco_sugerido, propor  # noqa: E402

SEMENTE = 2026
SEMANAS = 52
N_PRODUTOS = 40

REGRAS = {
    "Bebidas": RegraCategoria("Bebidas", Decimal("0.28"), Decimal("0.20"), Decimal("0.06")),
    "Mercearia": RegraCategoria("Mercearia", Decimal("0.35"), Decimal("0.25"), Decimal("0.06")),
    "Frios e laticínios": RegraCategoria("Frios e laticínios", Decimal("0.32"), Decimal("0.22"), Decimal("0.06")),
    "Limpeza e descartáveis": RegraCategoria("Limpeza e descartáveis", Decimal("0.40"), Decimal("0.28"), Decimal("0.06")),
}

PREMISSAS = {
    "inflacao_semanal_custo": 0.002,
    "choques_de_fornecedor": "+8% a +14% em 3 semanas fixas (14, 29 e 41), atingindo 60% dos produtos da categoria sorteada",
    "frequencia_nota_por_produto": "uma nota a cada 2 semanas, em media",
    "politica_A": "revisao manual a cada 13 semanas, reprecificando todos os itens para a margem alvo",
    "politica_B": "proposta a cada nota; operador confirma 85% dos reajustes com 1 semana de atraso; 'acompanhar' e 'manter' nao mudam o preco",
    "erros_de_embalagem_injetados": "2% das notas chegam com custo multiplicado por 12 (caixa lançada como unidade)",
    "volume": "constante por produto (isola o efeito do preco)",
    "limite_da_politica_A": "A conhece o custo real de todos os itens no dia da revisão (na prática exigiria reler todas as notas do trimestre); é um adversário favorecido de propósito",
}
SEMANAS_CHOQUE = {14: "Bebidas", 29: "Mercearia", 41: "Frios e laticínios"}
PROB_CONFIRMA = 0.85
ATRASO_B = 1
REVISAO_A = 13
PROB_ERRO_EMBALAGEM = 0.02


def gerar_produtos(rng: np.random.Generator) -> pd.DataFrame:
    cats = list(REGRAS)
    linhas = []
    for i in range(N_PRODUTOS):
        cat = cats[i % len(cats)]
        custo0 = float(np.round(rng.uniform(1.2, 14.0), 2))
        linhas.append({"produto_id": i + 1, "produto": f"Produto fictício {i + 1:02d}", "categoria": cat,
                       "custo_inicial": custo0, "unidades_semana": int(rng.integers(20, 220))})
    df = pd.DataFrame(linhas)
    df["preco_inicial"] = [float(preco_sugerido(Decimal(str(c)), REGRAS[k])) for c, k in zip(df["custo_inicial"], df["categoria"])]
    return df


def gerar_custos(produtos: pd.DataFrame, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Custo real por produto/semana e indicador de nota recebida (com erro de embalagem injetado)."""
    n = len(produtos)
    custo = np.zeros((n, SEMANAS))
    nivel = produtos["custo_inicial"].to_numpy().copy()
    for s in range(SEMANAS):
        nivel = nivel * (1 + PREMISSAS["inflacao_semanal_custo"] + rng.normal(0, 0.003, n))
        if s in SEMANAS_CHOQUE:
            alvo = (produtos["categoria"] == SEMANAS_CHOQUE[s]).to_numpy() & (rng.random(n) < 0.6)
            nivel = np.where(alvo, nivel * rng.uniform(1.08, 1.14, n), nivel)
        custo[:, s] = nivel
    nota = rng.random((n, SEMANAS)) < 0.5
    nota[:, 0] = True
    erro = nota & (rng.random((n, SEMANAS)) < PROB_ERRO_EMBALAGEM) & (np.arange(SEMANAS) > 0)
    return custo, np.where(erro, 2, np.where(nota, 1, 0))  # 0 sem nota, 1 nota ok, 2 nota com erro de embalagem


def simular(produtos: pd.DataFrame, custo: np.ndarray, nota: np.ndarray, rng: np.random.Generator,
            gatilho: tuple[str, ...] = ("reajustar",)) -> dict:
    """gatilho: quais status da proposta o operador costuma confirmar (B1: so abaixo do minimo; B2: tambem abaixo da meta)."""
    n = len(produtos)
    regras = [REGRAS[c] for c in produtos["categoria"]]
    unid = produtos["unidades_semana"].to_numpy()
    taxa = np.array([float(r.taxa_variavel) for r in regras])
    alvo = np.array([float(r.margem_alvo) for r in regras])
    minima = np.array([float(r.margem_minima) for r in regras])

    def preco_meta(s: int) -> np.ndarray:
        return np.array([float(preco_sugerido(Decimal(str(round(custo[i, s], 4))), regras[i])) for i in range(n)])

    preco_a = produtos["preco_inicial"].to_numpy().copy()
    preco_b = preco_a.copy()
    custo_visto_b = custo[:, 0].copy()
    pendentes: dict[int, tuple[int, float]] = {}  # produto -> (semana de aplicacao, preco proposto)
    erros_detectados = erros_injetados = 0
    reajustes_b = 0
    alteracoes_a = 0

    margem_a, margem_b, abaixo_a, abaixo_b, perda_a, perda_b = ([] for _ in range(6))
    for s in range(SEMANAS):
        if s > 0 and s % REVISAO_A == 0:
            novo_a = preco_meta(s)
            alteracoes_a += int((np.abs(novo_a - preco_a) > 0.005).sum())
            preco_a = novo_a
        for i in list(pendentes):
            if pendentes[i][0] <= s:
                preco_b[i] = pendentes[i][1]
                del pendentes[i]
                reajustes_b += 1
        for i in range(n):
            if nota[i, s] == 0:
                continue
            custo_nota = custo[i, s] * (12 if nota[i, s] == 2 else 1)
            prop = propor(produtos["produto"][i], Decimal(str(round(custo_visto_b[i], 4))), Decimal(str(round(custo_nota, 4))),
                          Decimal(str(round(preco_b[i], 2))), regras[i])
            if nota[i, s] == 2:
                erros_injetados += 1
                erros_detectados += prop.status == "revisar_custo"
                continue  # operador corrige a nota; custo continua o anterior
            custo_visto_b[i] = custo_nota
            if prop.status in gatilho and rng.random() < PROB_CONFIRMA:
                pendentes[i] = (s + ATRASO_B, float(prop.preco_sugerido))
        mr_a = (preco_a * (1 - taxa) - custo[:, s]) / preco_a
        mr_b = (preco_b * (1 - taxa) - custo[:, s]) / preco_b
        receita_a, receita_b = preco_a * unid, preco_b * unid
        margem_a.append(float(((preco_a * (1 - taxa) - custo[:, s]) * unid).sum() / receita_a.sum()))
        margem_b.append(float(((preco_b * (1 - taxa) - custo[:, s]) * unid).sum() / receita_b.sum()))
        abaixo_a.append(float((mr_a < minima).mean()))
        abaixo_b.append(float((mr_b < minima).mean()))
        meta = preco_meta(s)
        perda_a.append(float(np.clip(meta - preco_a, 0, None).dot(unid)))
        perda_b.append(float(np.clip(meta - preco_b, 0, None).dot(unid)))
    return {"semana": np.arange(1, SEMANAS + 1), "margem_a": np.array(margem_a), "margem_b": np.array(margem_b),
            "abaixo_a": np.array(abaixo_a), "abaixo_b": np.array(abaixo_b), "perda_a": np.array(perda_a),
            "perda_b": np.array(perda_b), "erros_injetados": erros_injetados, "erros_detectados": int(erros_detectados),
            "reajustes_b": reajustes_b, "alteracoes_a": alteracoes_a, "alvo_medio": float(np.average(alvo, weights=unid))}


def grafico_margem(r: dict, r2: dict, saida: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7.4), sharex=True, gridspec_kw={"height_ratios": [1.5, 1]})
    ax1.plot(r["semana"], r["margem_a"] * 100, color=PALETA["vermelho"], lw=2.2, label="A: revisão manual a cada 13 semanas")
    ax1.plot(r["semana"], r["margem_b"] * 100, color=PALETA["azul"], lw=2.2, label="B1: proposta por nota, age só abaixo da margem mínima")
    ax1.plot(r2["semana"], r2["margem_b"] * 100, color=PALETA["verde"], lw=2.6, label="B2: proposta por nota, age também abaixo da meta")
    ax1.axhline(r["alvo_medio"] * 100, color=PALETA["cinza"], ls="--", lw=1.2)
    ax1.text(1, r["alvo_medio"] * 100 + 0.3, "meta média das categorias", color=PALETA["texto_suave"], fontsize=9)
    for s, cat in SEMANAS_CHOQUE.items():
        ax1.axvline(s, color=PALETA["mel"], ls=":", lw=1)
        ax1.text(s + 0.3, 37.8, f"choque\n{cat}", fontsize=8, color=PALETA["mel"], va="top")
    ax1.set_ylim(29, 38)
    ax1.set_ylabel("Margem de contribuição (%)")
    ax1.set_title("Margem semanal por política de reprecificação")
    ax1.grid(axis="y")
    ax1.legend(loc="lower left", fontsize=9.5)
    ax2.fill_between(r["semana"], r["abaixo_a"] * 100, color=PALETA["vermelho"], alpha=0.25)
    ax2.plot(r["semana"], r["abaixo_a"] * 100, color=PALETA["vermelho"], lw=1.8, label="A")
    ax2.plot(r["semana"], r["abaixo_b"] * 100, color=PALETA["azul"], lw=2.0, label="B1")
    ax2.plot(r2["semana"], r2["abaixo_b"] * 100, color=PALETA["verde"], lw=2.2, label="B2")
    ax2.set_ylabel("% de produtos abaixo\nda margem mínima")
    ax2.set_xlabel("Semana")
    ax2.grid(axis="y")
    ax2.legend(loc="upper right")
    salvar_figura(fig, saida)


def grafico_tela(propostas: list, saida: Path) -> None:
    cores = {"manter": PALETA["verde"], "acompanhar": PALETA["azul"], "reajustar": PALETA["vermelho"], "revisar_custo": PALETA["mel"]}
    rotulo = {"manter": "Manter", "acompanhar": "Acompanhar", "reajustar": "Reajustar", "revisar_custo": "Revisar custo"}
    fig, ax = plt.subplots(figsize=(12.5, 0.9 + 0.72 * (len(propostas) + 1)))
    ax.axis("off")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, len(propostas) + 1.6)
    ax.text(0, len(propostas) + 1.25, "Finalizar nota: proposta de custo e preço (nada é gravado sem confirmação)", fontsize=14, fontweight="bold", color=PALETA["tinta"])
    cab = [("Produto", 0), ("Custo anterior", 23), ("Custo novo", 35), ("Variação", 45), ("Preço atual", 55), ("Margem atual", 64), ("Preço sugerido", 76), ("Ação", 88)]
    y = len(propostas) + 0.55
    for texto, x in cab:
        ax.text(x, y, texto, fontsize=9.5, fontweight="bold", color=PALETA["texto_suave"], va="center")
    for k, p in enumerate(propostas):
        y = len(propostas) - k - 0.2
        ax.add_patch(FancyBboxPatch((-0.5, y - 0.38), 101, 0.76, boxstyle="round,pad=0.0,rounding_size=0.15", fc="#f7f9fb", ec=PALETA["grade"], lw=0.8))
        revisar = p.status == "revisar_custo"  # regra: custo atipico nao exibe margem nem preco sugerido
        vals = [p.produto, brl(float(p.custo_anterior)), brl(float(p.custo_novo)), f"{float(p.variacao_custo) * 100:+.1f}%".replace(".", ","),
                brl(float(p.preco_atual)), "—" if revisar else pct(float(p.margem_atual)), "—" if revisar else brl(float(p.preco_sugerido))]
        for (texto, (_, x)) in zip(vals, cab[:-1]):
            ax.text(x, y, texto, fontsize=10, va="center", color=PALETA["tinta"])
        ax.add_patch(FancyBboxPatch((87.5, y - 0.26), 12.5, 0.52, boxstyle="round,pad=0.0,rounding_size=0.2", fc=cores[p.status], ec="none"))
        ax.text(93.75, y, rotulo[p.status], fontsize=8.5, color="white", ha="center", va="center", fontweight="bold")
    salvar_figura(fig, saida)


def grafico_guardrail(variacoes: np.ndarray, injetadas: np.ndarray, saida: Path) -> None:
    fig, ax = plt.subplots(figsize=(11, 5.2))
    normais = variacoes[~injetadas] * 100
    erradas = variacoes[injetadas] * 100
    bins = np.linspace(-20, 120, 71)
    ax.hist(np.clip(normais, -20, 120), bins=bins, color=PALETA["azul"], alpha=0.85, label=f"Notas corretas ({len(normais)})")
    ax.hist(np.clip(erradas, -20, 120), bins=bins, color=PALETA["mel"], alpha=0.95, label=f"Notas com erro de embalagem ({len(erradas)})")
    ax.axvline(40, color=PALETA["vermelho"], lw=2)
    ax.text(41.5, ax.get_ylim()[1] * 0.85, "limite 40%:\nacima disso o sistema\nnão propõe preço,\npede revisar a nota", color=PALETA["vermelho"], fontsize=10, va="top")
    ax.set_xlabel("Variação do custo em relação à nota anterior (%; valores acima de 120% agrupados)")
    ax.set_ylabel("Quantidade de notas")
    ax.set_title("Proteção contra erro de embalagem: o que a regra separa")
    ax.legend(loc="upper right")
    ax.grid(axis="y")
    salvar_figura(fig, saida)


def main() -> dict:
    aplicar_estilo()
    rng = np.random.default_rng(SEMENTE)
    produtos = gerar_produtos(rng)
    custo, nota = gerar_custos(produtos, rng)
    (RAIZ / "dados").mkdir(exist_ok=True)
    produtos.to_csv(RAIZ / "dados" / "produtos_sinteticos.csv", index=False)
    pd.DataFrame(custo.T, columns=produtos["produto_id"]).rename_axis("semana").to_csv(RAIZ / "dados" / "custo_semanal_sintetico.csv")

    r = simular(produtos, custo, nota, np.random.default_rng(SEMENTE + 1))
    r2 = simular(produtos, custo, nota, np.random.default_rng(SEMENTE + 1), gatilho=("reajustar", "acompanhar"))

    # variacao de custo de TODAS as notas (corretas e com erro) pela mesma regra do produto
    var, inj = [], []
    for i in range(len(produtos)):
        visto = custo[i, 0]
        for s in range(1, SEMANAS):
            if nota[i, s] == 0:
                continue
            novo = custo[i, s] * (12 if nota[i, s] == 2 else 1)
            var.append((novo - visto) / visto)
            inj.append(nota[i, s] == 2)
            if nota[i, s] == 1:
                visto = novo
    var, inj = np.array(var), np.array(inj)

    # tela de exemplo: 7 itens de uma nota na semana do segundo choque (29)
    s = 29
    exemplo = []
    for i in np.where(produtos["categoria"] == SEMANAS_CHOQUE[s])[0][:5]:
        exemplo.append(propor(produtos["produto"][i], Decimal(str(round(custo[i, s - 1], 4))), Decimal(str(round(custo[i, s], 4))),
                              Decimal(str(round(produtos["preco_inicial"][i], 2))), REGRAS[produtos["categoria"][i]]))
    i0 = int(np.where(produtos["categoria"] == "Bebidas")[0][2])
    exemplo.append(propor(produtos["produto"][i0], Decimal(str(round(custo[i0, s], 4))), Decimal(str(round(custo[i0, s] * 12, 4))),
                          Decimal(str(round(produtos["preco_inicial"][i0], 2))), REGRAS["Bebidas"]))
    img = RAIZ / "imagens"
    grafico_tela(exemplo, img / "tela_proposta_de_preco.png")
    grafico_margem(r, r2, img / "margem_semanal_politicas.png")
    grafico_guardrail(var, inj, img / "protecao_erro_de_embalagem.png")

    def bloco(x: dict, chave_m: str, chave_a: str, chave_p: str) -> dict:
        return {"margem_media": round(float(x[chave_m].mean()), 4), "produtos_abaixo_da_minima_media": round(float(x[chave_a].mean()), 4),
                "receita_nao_capturada_brl_ano": round(float(x[chave_p].sum()), 2)}

    resumo = {
        "aviso": "Dados e comportamento do operador sintéticos; o resultado mostra o método de medição, não o desempenho de uma empresa real.",
        "premissas": PREMISSAS,
        "produtos": int(len(produtos)),
        "semanas": SEMANAS,
        "meta_media_ponderada": round(r["alvo_medio"], 4),
        "politicas": {
            "A_revisao_manual_trimestral": {**bloco(r, "margem_a", "abaixo_a", "perda_a"), "alteracoes_de_preco": r["alteracoes_a"]},
            "B1_proposta_por_nota_age_abaixo_do_minimo": {**bloco(r, "margem_b", "abaixo_b", "perda_b"), "alteracoes_de_preco": r["reajustes_b"]},
            "B2_proposta_por_nota_age_abaixo_da_meta": {**bloco(r2, "margem_b", "abaixo_b", "perda_b"), "alteracoes_de_preco": r2["reajustes_b"]},
        },
        "erros_de_embalagem": {"injetados": r["erros_injetados"], "detectados_pela_regra": r["erros_detectados"]},
        "nota_de_transparencia": "A primeira versão do experimento só tinha A e B1, e B1 teve margem menor que A (B1 só age abaixo do mínimo; A reprecifica tudo para a meta a cada 13 semanas). B2 foi acrescentada depois de ver esse resultado, para separar o efeito da regra de gatilho do efeito da frequência. As três políticas são publicadas.",
        "como_medir": "Margem semanal ponderada por volume; % de produtos abaixo da margem mínima; receita não capturada = soma de (preço-meta - preço praticado) x unidades quando o preço está abaixo da meta.",
    }
    gravar_json(RAIZ / "resultados" / "metricas.json", resumo)
    return resumo


if __name__ == "__main__":
    import json

    print(json.dumps(main(), ensure_ascii=False, indent=2))
