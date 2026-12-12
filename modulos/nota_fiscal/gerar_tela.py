"""Imagem de USO do modulo: a tela de conferencia de uma nota, montada com os resultados da simulacao.

Cada linha mostra o que o sistema propoe e o que o operador precisou fazer (conferir, corrigir ou cadastrar).
Le resultados/resultado_por_item.csv (gerado por executar.py); nao recalcula nada.
Uso:  python gerar_tela.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ.parents[1]))
sys.path.insert(0, str(RAIZ))
from comum.estilo import PALETA, aplicar_estilo, salvar_figura  # noqa: E402
from pareamento import Produto, sugerir  # noqa: E402


def escolher_nota(res: pd.DataFrame) -> int:
    """Primeira nota (a partir da 40) com 8 a 10 linhas e os quatro casos: memoria, pareamento, ambigua e item novo."""
    for n, g in res[res["nota"] >= 40].groupby("nota"):
        if 8 <= len(g) <= 10 and {"memoria", "pareamento", "ambigua", "sem_sugestao"} <= set(g["origem"]):
            return int(n)
    raise ValueError("Nenhuma nota com os quatro casos (memoria, pareamento, ambigua, item novo) no intervalo.")


def main() -> Path:
    aplicar_estilo()
    res = pd.read_csv(RAIZ / "resultados" / "resultado_por_item.csv")
    catalogo = pd.read_csv(RAIZ / "dados" / "catalogo_produtos.csv")
    cat = catalogo.set_index("id")["nome"].to_dict()
    produtos = [Produto(int(r.id), r.nome, r.categoria) for r in catalogo.itertuples()]
    n = escolher_nota(res)
    g = res[res["nota"] == n].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(14, 1.2 + 0.72 * (len(g) + 1)))
    ax.axis("off"); ax.set_xlim(0, 100); ax.set_ylim(0, len(g) + 1.7)
    ax.text(0, len(g) + 1.35, f"Conferência da nota nº {n} · {g['fornecedor'][0]} · {g['data'][0]}", fontsize=14, fontweight="bold", color=PALETA["tinta"])
    cab = [("Descrição na nota", 0), ("Emb.", 31), ("Produto proposto", 40), ("Origem", 70), ("Situação", 86)]
    y = len(g) + 0.6
    for t, x in cab:
        ax.text(x, y, t, fontsize=9.5, fontweight="bold", color=PALETA["texto_suave"], va="center")
    for k, r in g.iterrows():
        y = len(g) - k - 0.2
        ax.add_patch(FancyBboxPatch((-0.5, y - 0.36), 101, 0.72, boxstyle="round,pad=0,rounding_size=0.15", fc="#f7f9fb", ec=PALETA["grade"], lw=0.8))
        fator = f"{int(r['unidades_por_embalagem_real'])}×" if r["unidades_por_embalagem_real"] > 1 else "1×"
        if r["origem"] == "ambigua":
            opcoes = [p.nome.split(" ", 1)[1][:18] if " " in p.nome else p.nome for p, _ in sugerir(r["descricao_nota"], produtos, 3)]
            nome, origem, situacao, cor = "Escolher: " + " · ".join(opcoes), "Empate entre candidatos", "Operador escolhe", PALETA["azul"]
        elif r["sugestao_exibida"]:
            nome = cat[int(r["produto_proposto"])]
            origem = "Memória do fornecedor" if r["origem"] == "memoria" else f"Pareamento ({r['score']:.2f})".replace(".", ",")
            situacao, cor = ("Conferido", PALETA["verde"]) if bool(r["sugestao_correta"]) else ("Corrigido", PALETA["vermelho"])
        else:
            nome, origem, situacao, cor = "— sem sugestão —", "Abaixo do limiar", "Cadastro novo", PALETA["mel"]
        ax.text(0, y, str(r["descricao_nota"])[:44], fontsize=9.5, va="center", color=PALETA["tinta"])
        ax.text(31, y, f"{r['unidade_nota']} {fator}", fontsize=9.5, va="center", color=PALETA["tinta"])
        ax.text(40, y, nome[:46], fontsize=9.5, va="center", color=PALETA["tinta"])
        ax.text(70, y, origem, fontsize=9, va="center", color=PALETA["texto_suave"])
        ax.add_patch(FancyBboxPatch((85.5, y - 0.24), 14.2, 0.48, boxstyle="round,pad=0,rounding_size=0.2", fc=cor, ec="none"))
        ax.text(92.6, y, situacao, fontsize=8.3, color="white", ha="center", va="center", fontweight="bold")
    ax.text(0, 0.05, "Preço e custo nunca vêm da sugestão: ficam em branco até o operador digitar o valor da nota.", fontsize=9.5, color=PALETA["texto_suave"], style="italic")
    saida = RAIZ / "imagens" / "tela_conferencia_da_nota.png"
    salvar_figura(fig, saida, rodape="Dados sintéticos: notas e fornecedores fictícios.")
    return saida


if __name__ == "__main__":
    print(main())
