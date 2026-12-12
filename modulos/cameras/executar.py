"""Modulo 5: IA em cameras de monitoramento, com privacidade por padrao (sem reconhecimento facial).

Tres medicoes, todas sobre dados SINTETICOS:
  1. anonimizacao: quanto dos pixels de pessoa fica coberto, conforme a margem de seguranca e o recall do detector;
  2. fluxo e fila: minutos de alerta e espera media com 1 e com 2 caixas (so contagens, nenhuma imagem);
  3. verificacao por foto: como o limite de confianca troca cobertura por erro (modelo HIPOTETICO).

Uso:  python executar.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ.parents[1]))
sys.path.insert(0, str(RAIZ))
from cena_sintetica import ALTURA, LARGURA, gerar_cena  # noqa: E402
from comum.estilo import PALETA, aplicar_estilo, gravar_json, pct, salvar_figura  # noqa: E402
from detector import DetectorSimulado  # noqa: E402
from fluxo import FIM, INICIO, LIMITE_FILA, MINUTOS_ALERTA, gerar_chegadas, simular_dia  # noqa: E402
from privacidade import anonimizar, cobertura_de_pixels, verificar  # noqa: E402
from verificacao import LIMITE_CONFIANCA  # noqa: E402

SEMENTE = 314
ERRO_POSICAO = 0.06
RECALLS = (0.90, 0.95, 0.99)
MARGENS = (0.0, 0.10, 0.20, 0.30)
N_CENAS = 400


def medir_cobertura() -> pd.DataFrame:
    linhas = []
    for recall in RECALLS:
        rng = np.random.default_rng(SEMENTE)
        det = DetectorSimulado(recall, ERRO_POSICAO, rng, falsos_positivos=0.0)
        acumulado = {m: [] for m in MARGENS}
        for _ in range(N_CENAS):
            cena = gerar_cena(rng, int(rng.integers(1, 6)))
            caixas = det.detectar(cena)
            for m in MARGENS:
                acumulado[m].append(cobertura_de_pixels(cena["gabarito"], caixas, m, LARGURA, ALTURA))
        for m, v in acumulado.items():
            linhas.append({"recall_detector": recall, "margem": m, "cobertura_media": float(np.mean(v)), "cenas_com_cobertura_total": float(np.mean(np.array(v) > 0.999))})
    return pd.DataFrame(linhas)


def grafico_antes_depois(saida: Path) -> dict:
    rng = np.random.default_rng(SEMENTE + 5)
    cena = gerar_cena(rng, 4)
    caixas = [g["caixa"] for g in cena["gabarito"]]
    completa = anonimizar(cena["imagem"], caixas)
    com_falha = anonimizar(cena["imagem"], caixas[:-1])   # o detector "perdeu" a ultima pessoa
    ver = verificar(cena["imagem"], completa, caixas)
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.6))
    titulos = ["Quadro original (silhuetas sintéticas)", "Anonimizado: todas detectadas", "Falso negativo: 1 pessoa não detectada"]
    for a, im, t in zip(ax, (cena["imagem"], completa, com_falha), titulos):
        a.imshow(im); a.set_title(t, fontsize=11.5); a.axis("off")
    x0, y0, x1, y1 = caixas[-1]
    ax[2].add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec=PALETA["vermelho"], lw=2.4, ls="--"))
    ax[2].text(x0, y0 - 6, "continua visível", color=PALETA["vermelho"], fontsize=10, fontweight="bold")
    fig.suptitle("Anonimização no próprio computador: funciona tanto quanto o detector acerta", x=0.01, ha="left", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    salvar_figura(fig, saida, rodape="Dados sintéticos para demonstração. Nenhuma imagem de pessoa real.")
    return {k: round(v, 4) if isinstance(v, float) else v for k, v in ver.items()}


def grafico_cobertura(df: pd.DataFrame, saida: Path) -> None:
    fig, ax = plt.subplots(figsize=(10.5, 5.2))
    cores = {0.90: PALETA["vermelho"], 0.95: PALETA["mel"], 0.99: PALETA["verde"]}
    for r, g in df.groupby("recall_detector"):
        ax.plot(g["margem"] * 100, g["cobertura_media"] * 100, marker="o", lw=2.6, color=cores[r], label=f"Detector acerta {r:.0%} das pessoas")
        ax.text(g["margem"].iloc[-1] * 100 + 0.8, g["cobertura_media"].iloc[-1] * 100, f"{g['cobertura_media'].iloc[-1]:.1%}".replace(".", ","), va="center", color=cores[r], fontsize=10)
    ax.set_xlabel("Margem de segurança ao redor da caixa (% do tamanho da pessoa)")
    ax.set_ylabel("Pixels de pessoa anonimizados (%)")
    ax.set_title("Margem corrige erro de posição; só o detector corrige pessoa perdida")
    ax.set_ylim(80, 101); ax.set_xlim(-1, 36); ax.grid(axis="y"); ax.legend(loc="lower right")
    salvar_figura(fig, saida, rodape=f"Dados sintéticos: {N_CENAS} cenas por cenário, erro de posição do detector = {ERRO_POSICAO:.0%} do tamanho da caixa.")


def grafico_fila(m1: pd.DataFrame, m2: pd.DataFrame, e1: np.ndarray, e2: np.ndarray, saida: Path) -> dict:
    fig, (a, b) = plt.subplots(2, 1, figsize=(11.5, 7.4), gridspec_kw={"height_ratios": [1.6, 1]})
    horas = (m1["minuto"] - INICIO) / 60 + INICIO / 60
    a.plot(horas, m1["pessoas_no_caixa"], color=PALETA["vermelho"], lw=1.7, label="1 caixa")
    a.plot(horas, m2["pessoas_no_caixa"], color=PALETA["verde"], lw=1.7, label="2 caixas")
    a.axhline(LIMITE_FILA, color=PALETA["cinza"], ls="--", lw=1.2)
    a.text(14.3, LIMITE_FILA + 1.2, f"limite do alerta ({LIMITE_FILA} pessoas por {MINUTOS_ALERTA} min)", color=PALETA["texto_suave"], fontsize=9)
    a.fill_between(horas, 0, m1["pessoas_no_caixa"].max() + 1, where=m1["alerta_fila"], color=PALETA["vermelho"], alpha=0.10)
    a.set_ylabel("Pessoas na zona do caixa"); a.set_title("Fila no caixa ao longo do dia: 1 caixa x 2 caixas"); a.grid(axis="y"); a.legend(loc="upper right")
    a.set_xticks(range(6, 21, 2)); a.set_xticklabels([f"{h}h" for h in range(6, 21, 2)])
    por_hora = pd.DataFrame({"1 caixa": m1.groupby("hora")["alerta_fila"].sum(), "2 caixas": m2.groupby("hora")["alerta_fila"].sum()})
    x = np.arange(len(por_hora))
    b.bar(x - 0.2, por_hora["1 caixa"], 0.4, color=PALETA["vermelho"], label="1 caixa")
    b.bar(x + 0.2, por_hora["2 caixas"], 0.4, color=PALETA["verde"], label="2 caixas")
    b.set_xticks(x); b.set_xticklabels([f"{h}h" for h in por_hora.index]); b.set_ylabel("Minutos em alerta"); b.set_xlabel("Hora do dia")
    b.set_title("Em quais horas a fila passa do limite", fontsize=12.5); b.grid(axis="y"); b.legend(loc="upper right")
    fig.tight_layout()
    salvar_figura(fig, saida, rodape="Dados sintéticos: apenas contagens por minuto; nenhuma imagem é guardada.")
    return {"alerta_minutos": {"1_caixa": int(m1["alerta_fila"].sum()), "2_caixas": int(m2["alerta_fila"].sum())},
            "espera_media_min": {"1_caixa": round(float(e1.mean()), 2), "2_caixas": round(float(e2.mean()), 2)},
            "espera_p90_min": {"1_caixa": round(float(np.percentile(e1, 90)), 2), "2_caixas": round(float(np.percentile(e2, 90)), 2)},
            "horas_com_mais_alerta_1_caixa": [int(h) for h in por_hora["1 caixa"].sort_values(ascending=False).head(3).index]}


def curva_limiar(saida: Path) -> dict:
    """Modelo HIPOTETICO: confianca ~ Beta(6,2) quando acerta e Beta(3,3) quando erra; 85% de acerto bruto."""
    rng = np.random.default_rng(SEMENTE + 9)
    n = 20_000
    acerta = rng.random(n) < 0.85
    conf = np.where(acerta, rng.beta(6, 2, n), rng.beta(3, 3, n))
    limiares = np.linspace(0, 0.95, 96)
    cobertura = np.array([(conf >= t).mean() for t in limiares])
    erro = np.array([((~acerta) & (conf >= t)).sum() / max((conf >= t).sum(), 1) for t in limiares])
    i = int(np.argmin(np.abs(limiares - LIMITE_CONFIANCA)))
    fig, ax = plt.subplots(figsize=(10.5, 5.2))
    ax.plot(cobertura * 100, erro * 100, color=PALETA["azul"], lw=2.6)
    ax.scatter([cobertura[i] * 100], [erro[i] * 100], s=90, color=PALETA["mel"], zorder=5)
    ax.annotate(f"limite {LIMITE_CONFIANCA:.2f}: decide {cobertura[i]:.0%} das fotos,\nerra {erro[i]:.1%} das decididas; o resto vai para \"não deu para ver\"",
                (cobertura[i] * 100, erro[i] * 100), xytext=(8, 15), textcoords="offset points", fontsize=10, color=PALETA["tinta"],
                bbox=dict(boxstyle="round,pad=0.4", fc="white", ec=PALETA["grade"]))
    ax.set_xlabel("Fotos decididas pelo sistema (% do total)"); ax.set_ylabel("Erro entre as decididas (%)")
    ax.set_title("Limite de confiança: quanto se decide x quanto se erra"); ax.grid(axis="y")
    salvar_figura(fig, saida, rodape="Simulação com modelo HIPOTÉTICO (acerto bruto de 85%). Mostra o trade-off, não o desempenho de um modelo real.")
    return {"limite": LIMITE_CONFIANCA, "cobertura": round(float(cobertura[i]), 4), "erro_entre_decididas": round(float(erro[i]), 4),
            "erro_sem_limite": round(float(erro[0]), 4), "premissa": "modelo hipotetico, acerto bruto de 85%"}


def main() -> dict:
    aplicar_estilo()
    img = RAIZ / "imagens"
    anonim = grafico_antes_depois(img / "anonimizacao_antes_depois.png")
    cob = medir_cobertura()
    cob.to_csv(RAIZ / "resultados" / "cobertura_anonimizacao.csv", index=False)
    grafico_cobertura(cob, img / "cobertura_anonimizacao.png")

    chegada, passeio = gerar_chegadas(SEMENTE)
    m1, e1 = simular_dia(chegada, passeio, 1, SEMENTE + 1)
    m2, e2 = simular_dia(chegada, passeio, 2, SEMENTE + 1)
    (RAIZ / "dados").mkdir(exist_ok=True)
    m1.merge(m2[["minuto", "pessoas_no_caixa", "alerta_fila"]], on="minuto", suffixes=("_1_caixa", "_2_caixas")).to_csv(RAIZ / "dados" / "contagens_por_minuto_sinteticas.csv", index=False)
    fila = grafico_fila(m1, m2, e1, e2, img / "fila_no_caixa.png")
    limiar = curva_limiar(img / "limite_de_confianca.png")

    pior = cob[(cob["margem"] == 0.20)].set_index("recall_detector")["cobertura_media"]
    resumo = {
        "aviso": "Dados sintéticos; silhuetas abstratas; nenhuma imagem de pessoa real. Não existe reconhecimento facial neste repositório.",
        "anonimizacao": {"verificacao_cena_exemplo": anon_fmt(anonim), "cobertura_margem_20pct": {f"recall_{r:.0%}": round(float(v), 4) for r, v in pior.items()},
                         "erro_de_posicao_simulado": ERRO_POSICAO, "licao": "A margem corrige erro de posição; pessoa não detectada (falso negativo) não é coberta por nenhuma margem."},
        "fila": fila,
        "verificacao_por_foto": limiar,
        "como_medir": "Anonimização: pixels de pessoa (gabarito) cobertos / pixels de pessoa. Fila: minutos acima do limite e espera por cliente na mesma série de chegadas. Verificação: cobertura x erro ao variar o limite.",
    }
    gravar_json(RAIZ / "resultados" / "metricas.json", resumo)
    return resumo


def anon_fmt(d: dict) -> dict:
    return d


if __name__ == "__main__":
    import json

    print(json.dumps(main(), ensure_ascii=False, indent=2))
