"""Exporta os dados do modelo para a pagina interativa (docs/dados/fluxo_interativo.json) e gera casos de
verificacao do simulador (resultados/verificacao_simulador.json) para o teste que compara Python x JavaScript.

Roda apos executar.py (usa o mesmo gerador, mesma semente). Nada aqui e' dado real.
Uso:  python exportar_interativo.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ.parents[1]))
sys.path.insert(0, str(RAIZ))
import executar as ex  # noqa: E402

HORIZONTE_MAX = ex.HORIZONTE_SIMULADOR
CASOS_VERIFICACAO = [(9000.0, 3, 0.02), (4500.0, 6, 0.0), (20000.0, 10, 0.035), (1500.0, 2, 0.015), (12000.0, 12, 0.025)]


def r2(serie) -> list[float]:
    return [round(float(v), 2) for v in serie]


def main() -> dict:
    rng = np.random.default_rng(ex.SEMENTE)
    vendas = ex.gerar_vendas(rng)
    despesas = ex.gerar_despesas_fixas(vendas, rng)
    compras = ex.gerar_compras(vendas, rng)
    modelo = ex.Modelo(vendas, despesas, compras)
    bt = ex.executar_backtest(modelo)
    limite = pd.Timestamp(ex.FIM) - pd.Timedelta(days=HORIZONTE_MAX)
    cortes = [c for c in bt["corte"] if c <= limite]
    saida_cortes, verificacao = [], []
    for c in cortes:
        dias = pd.date_range(c + pd.Timedelta(days=1), periods=28, freq="D")
        hist = modelo.saldo_real[(modelo.saldo_real.index > c - pd.Timedelta(days=28)) & (modelo.saldo_real.index <= c)]
        base = modelo.projetar(c, HORIZONTE_MAX, 1.0)
        saida_cortes.append({
            "corte": str(c.date()),
            "historico": r2(hist),
            "base100": r2(base),
            "cauteloso28": r2(modelo.projetar(c, 28, 1 - ex.VARIACAO_CENARIO)),
            "otimista28": r2(modelo.projetar(c, 28, 1 + ex.VARIACAO_CENARIO)),
            "realizado28": r2(modelo.saldo_real[dias]),
        })
    for c in [cortes[0], cortes[len(cortes) // 3], cortes[2 * len(cortes) // 3], cortes[-1]]:
        for valor, parcelas, juros in CASOS_VERIFICACAO:
            s = ex.simular_compra(modelo, c, valor, parcelas, juros, HORIZONTE_MAX)
            verificacao.append({"corte": str(c.date()), "valor": valor, "parcelas": parcelas, "juros_mes": juros,
                                "parcela": round(s["parcela"], 2), "custo_extra_juros": round(s["custo_extra_juros"], 2), "colchao": round(s["colchao"], 2),
                                "a_vista": s["resumo_a_vista"], "parcelado": s["resumo_parcelado"], "veredito": s["veredito"]})
    pacote = {"aviso": "Dados sintéticos gerados com semente fixa; não representam empresa real.", "variacao_cenario": ex.VARIACAO_CENARIO,
              "horizonte_max": HORIZONTE_MAX, "cortes": saida_cortes}
    destino = RAIZ.parents[1] / "docs" / "dados"
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "fluxo_interativo.json").write_text(json.dumps(pacote, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (RAIZ / "resultados" / "verificacao_simulador.json").write_text(json.dumps(verificacao, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"cortes": len(saida_cortes), "casos_verificacao": len(verificacao)}


if __name__ == "__main__":
    print(main())
