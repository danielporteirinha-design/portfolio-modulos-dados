"""Modulo 4: cadastro de imagem de produto (filtro de qualidade + remocao de fundo + padronizacao).

Gera 60 fotos SINTETICAS com gabarito exato e mede:
  * filtro de qualidade: quantos defeitos conhecidos sao reprovados (e quantas fotos boas sao reprovadas por engano);
  * recorte: IoU entre a mascara encontrada e a mascara verdadeira do produto;
  * tempo de processamento por foto.
Os casos em que o recorte falha (ex.: embalagem branca) ficam na tabela de resultados, nao so os que deram certo.

Uso:  python executar.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ.parents[1]))
sys.path.insert(0, str(RAIZ))
from comum.estilo import PALETA, aplicar_estilo, gravar_json, pct, salvar_figura  # noqa: E402
from fotos_sinteticas import gerar_lote  # noqa: E402
from tratamento_imagem import avaliar_qualidade, calibrar_nitidez, iou, padronizar, segmentar  # noqa: E402

SEMENTE = 77
SEMENTE_CALIBRACAO = 11   # lote DIFERENTE do lote de teste: o limiar nao e ajustado nas fotos que serao avaliadas
LIMIAR_PALPITE = 60.0     # primeira tentativa, antes de calibrar (mantida no relatorio)
N_FOTOS = 60
LIMITE_IOU_BOM = 0.90
ROTULO_MOTIVO = {"desfocada": "desfocada", "iluminacao": "iluminação", "resolucao_baixa": "resolução baixa"}
DEFEITO_ESPERADO = {"desfocada": "desfocada", "escura": "iluminacao", "baixa_resolucao": "resolucao_baixa"}


def processar(lote: list[dict], nitidez_min: float, segmentar_fotos: bool = True) -> pd.DataFrame:
    linhas = []
    for i, item in enumerate(lote):
        t0 = time.perf_counter()
        q = avaliar_qualidade(item["foto"], nitidez_min)
        linha = {"foto": f"foto_{i + 1:02d}", "forma": item["forma"], "defeito_real": item["defeito"], "embalagem_branca": item["branca"],
                 "aprovada": q.aprovada, "motivo": q.motivo, "nitidez": round(q.nitidez, 1), "brilho": round(q.brilho, 1),
                 "iou": np.nan}
        if q.aprovada and segmentar_fotos:
            mascara = segmentar(item["foto"])
            gab = np.asarray(item["gabarito"]) > 127
            linha["iou"] = round(iou(mascara, gab), 4)
            item["mascara"], item["tratada"] = mascara, padronizar(item["foto"], mascara)[0]
        linha["ms"] = round((time.perf_counter() - t0) * 1000, 1)
        linhas.append(linha)
    return pd.DataFrame(linhas)


def calibrar() -> float:
    cal = gerar_lote(SEMENTE_CALIBRACAO, N_FOTOS)
    nit = [avaliar_qualidade(i["foto"], 0.0) for i in cal]
    nitidas = [q.nitidez for q, i in zip(nit, cal) if i["defeito"] == "ok"]
    desfocadas = [q.nitidez for q, i in zip(nit, cal) if i["defeito"] == "desfocada"]
    return calibrar_nitidez(nitidas, desfocadas)


def resumo_filtro(df: pd.DataFrame) -> dict:
    boas = df[df["defeito_real"] == "ok"]
    defeituosas = df[df["defeito_real"] != "ok"]
    return {"defeitos_reprovados": int((~defeituosas["aprovada"]).sum()), "defeitos_de_total": int(len(defeituosas)),
            "fotos_boas_reprovadas_por_engano": int((~boas["aprovada"]).sum()), "fotos_boas": int(len(boas))}


def metricas(df: pd.DataFrame) -> dict:
    defeituosas = df[df["defeito_real"] != "ok"]
    boas = df[df["defeito_real"] == "ok"]
    por_tipo = {}
    for tipo in ("desfocada", "escura", "baixa_resolucao"):
        sub = df[df["defeito_real"] == tipo]
        por_tipo[tipo] = {"fotos": int(len(sub)), "reprovadas": int((~sub["aprovada"]).sum()),
                          "reprovadas_pelo_motivo_certo": int((sub["motivo"] == DEFEITO_ESPERADO[tipo]).sum())}
    seg = df[df["aprovada"] & df["defeito_real"].eq("ok")]["iou"].dropna()
    return {
        "aviso": "Fotos sintéticas com gabarito exato; o resultado mostra o método de medição, não o desempenho com fotos reais.",
        "fotos": int(len(df)), "fotos_boas": int(len(boas)), "fotos_com_defeito": int(len(defeituosas)),
        "filtro_de_qualidade": {
            "defeitos_reprovados": int((~defeituosas["aprovada"]).sum()),
            "defeitos_aprovados_por_engano": int(defeituosas["aprovada"].sum()),
            "fotos_boas_reprovadas_por_engano": int((~boas["aprovada"]).sum()),
            "por_tipo": por_tipo,
        },
        "recorte_fotos_boas": {
            "fotos_avaliadas": int(len(seg)), "iou_mediano": round(float(seg.median()), 4), "iou_medio": round(float(seg.mean()), 4),
            "iou_minimo": round(float(seg.min()), 4), f"fotos_com_iou_maior_que_{LIMITE_IOU_BOM}": int((seg >= LIMITE_IOU_BOM).sum()),
            "embalagens_brancas": int(df[df["aprovada"] & df["embalagem_branca"]].shape[0]),
            "iou_mediano_embalagens_brancas": (round(float(df[df["aprovada"] & df["embalagem_branca"]]["iou"].median()), 4)
                                               if df[df["aprovada"] & df["embalagem_branca"]].shape[0] else None),
        },
        "tempo_por_foto_ms": {"mediano": round(float(df["ms"].median()), 1), "maximo": round(float(df["ms"].max()), 1)},
        "como_medir": "Qualidade: confusão entre defeito conhecido e aprovação do filtro. Recorte: IoU = área(interseção)/área(união) entre a máscara encontrada e a verdadeira.",
    }


def grafico_antes_depois(lote: list[dict], df: pd.DataFrame, saida: Path) -> None:
    boas = df[df["aprovada"] & df["defeito_real"].eq("ok") & (df["iou"] >= LIMITE_IOU_BOM)].sort_values("iou", ascending=False)
    ruim = df[df["aprovada"] & df["defeito_real"].eq("ok")].sort_values("iou").head(1)
    reprov = df[~df["aprovada"]].drop_duplicates("motivo").head(2)
    escolha = list(boas.index[[0, len(boas) // 3, 2 * len(boas) // 3]]) + list(ruim.index) + list(reprov.index)
    escolha = list(dict.fromkeys(escolha))[:6]
    fig, eixos = plt.subplots(2, len(escolha), figsize=(2.6 * len(escolha), 6.1))
    fig.suptitle("Cadastro de imagem: antes e depois", x=0.012, ha="left", fontsize=15, fontweight="bold")
    for c, idx in enumerate(escolha):
        item, linha = lote[idx], df.loc[idx]
        eixos[0, c].imshow(item["foto"]); eixos[0, c].set_title(f"{linha['foto']} · {linha['forma']}", fontsize=9.5, color=PALETA["texto_suave"])
        if linha["aprovada"]:
            eixos[1, c].imshow(item["tratada"])
            ok = linha["iou"] >= LIMITE_IOU_BOM
            eixos[1, c].set_title(f"IoU {linha['iou']:.2f}" + ("" if ok else " (recorte falhou)"), fontsize=10,
                                  color=PALETA["verde"] if ok else PALETA["vermelho"], fontweight="bold")
        else:
            eixos[1, c].imshow(np.full((10, 10, 3), 245, np.uint8))
            eixos[1, c].text(0.5, 0.5, f"Reprovada\n{ROTULO_MOTIVO[linha['motivo']]}\nrefazer a foto", ha="center", va="center", transform=eixos[1, c].transAxes,
                             fontsize=11, color=PALETA["mel"], fontweight="bold")
            eixos[1, c].set_title("não entra no cadastro", fontsize=10, color=PALETA["mel"], fontweight="bold")
        for a in (eixos[0, c], eixos[1, c]):
            a.set_xticks([]); a.set_yticks([])
            for s in a.spines.values():
                s.set_visible(False)
    eixos[0, 0].set_ylabel("Foto original", fontsize=11, color=PALETA["texto_suave"])
    eixos[1, 0].set_ylabel("Padronizada 800×800", fontsize=11, color=PALETA["texto_suave"])
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.subplots_adjust(hspace=0.22)
    salvar_figura(fig, saida)


def grafico_medicao(df: pd.DataFrame, m: dict, saida: Path) -> None:
    fig, (a, b) = plt.subplots(1, 2, figsize=(12.5, 5.0))
    seg = df[df["aprovada"] & df["defeito_real"].eq("ok")]
    a.hist(seg["iou"], bins=np.linspace(0, 1, 26), color=PALETA["azul"], alpha=0.9)
    a.axvline(LIMITE_IOU_BOM, color=PALETA["verde"], ls="--", lw=1.8)
    a.text(LIMITE_IOU_BOM - 0.01, a.get_ylim()[1] * 0.92, f"IoU ≥ {LIMITE_IOU_BOM}\n{m['recorte_fotos_boas'][f'fotos_com_iou_maior_que_{LIMITE_IOU_BOM}']} de {len(seg)} fotos",
           ha="right", va="top", color=PALETA["verde"], fontsize=10)
    a.set_title("Qualidade do recorte (IoU com o gabarito)", fontsize=12.5)
    a.set_xlabel("IoU (1,00 = recorte idêntico ao produto)"); a.set_ylabel("Fotos"); a.grid(axis="y")
    tipos = {"desfocada": "Desfocada", "escura": "Escura", "baixa_resolucao": "Resolução baixa"}
    xs = np.arange(len(tipos) + 1)
    totais = [m["filtro_de_qualidade"]["por_tipo"][t]["fotos"] for t in tipos] + [m["fotos_boas"]]
    certas = [m["filtro_de_qualidade"]["por_tipo"][t]["reprovadas_pelo_motivo_certo"] for t in tipos] + [m["fotos_boas"] - m["filtro_de_qualidade"]["fotos_boas_reprovadas_por_engano"]]
    b.bar(xs, totais, color=PALETA["grade"], label="Fotos no lote")
    b.bar(xs, certas, color=[PALETA["mel"]] * 3 + [PALETA["verde"]], label="Decisão correta do filtro")
    for x, t, c in zip(xs, totais, certas):
        b.text(x, t + 0.6, f"{c}/{t}", ha="center", fontsize=10.5, color=PALETA["tinta"])
    b.set_xticks(xs); b.set_xticklabels(list(tipos.values()) + ["Boas\n(aprovadas)"])
    b.set_title("Filtro de qualidade: defeitos barrados", fontsize=12.5); b.set_ylabel("Fotos"); b.grid(axis="y"); b.legend(loc="upper left")
    fig.tight_layout()
    salvar_figura(fig, saida)


def main() -> dict:
    aplicar_estilo()
    plt.rcParams["axes.axisbelow"] = True
    limiar = calibrar()
    teste_palpite = processar(gerar_lote(SEMENTE, N_FOTOS), LIMIAR_PALPITE, segmentar_fotos=False)
    lote = gerar_lote(SEMENTE, N_FOTOS)
    df = processar(lote, limiar)
    m = metricas(df)
    m["limiar_de_nitidez"] = {
        "calibrado_em_lote_separado": round(limiar, 2), "semente_calibracao": SEMENTE_CALIBRACAO, "semente_teste": SEMENTE,
        "primeira_tentativa_palpite": {"limiar": LIMIAR_PALPITE, **resumo_filtro(teste_palpite)},
        "apos_calibracao": resumo_filtro(df),
        "licao": "A variancia do laplaciano depende do conteudo da foto (garrafas lisas ficam em 41-60 mesmo nitidas); o limiar precisa ser calibrado com fotos reais da operacao.",
    }
    (RAIZ / "dados" / "fotos_originais").mkdir(parents=True, exist_ok=True)
    for i, item in enumerate(lote):
        item["foto"].save(RAIZ / "dados" / "fotos_originais" / f"foto_{i + 1:02d}.jpg", quality=85)
    (RAIZ / "resultados").mkdir(exist_ok=True)
    df.to_csv(RAIZ / "resultados" / "resultado_por_foto.csv", index=False)
    grafico_antes_depois(lote, df, RAIZ / "imagens" / "antes_e_depois.png")
    grafico_medicao(df, m, RAIZ / "imagens" / "medicao_recorte_e_filtro.png")
    gravar_json(RAIZ / "resultados" / "metricas.json", m)
    return m


if __name__ == "__main__":
    import json

    print(json.dumps(main(), ensure_ascii=False, indent=2))
