"""Modulo 1: fluxo de caixa projetado com conferencia da previsao.

Gera dados SINTETICOS de uma operacao de varejo alimentar, projeta o saldo de
caixa, mede o erro da previsao (backtest semana a semana) e simula uma compra
a vista contra parcelada sobre o saldo projetado.

Regras do modelo (propositalmente simples e auditaveis):
  * venda prevista de um dia = media dos mesmos dias da semana nas 4 ultimas semanas;
  * recebimento = venda x forma de pagamento (prazo em dias corridos e taxa);
  * compras previstas = media semanal paga nas 4 ultimas semanas (terca e sexta);
  * despesas fixas vem de um calendario conhecido;
  * tres cenarios: cauteloso (-5% nas vendas), provavel e otimista (+5%).

Uso:  python executar.py
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ.parents[1]))
from comum.estilo import PALETA, aplicar_estilo, brl, gravar_json, pct, salvar_figura  # noqa: E402

SEMENTE = 20260101
INICIO = date(2025, 1, 1)
FIM = date(2026, 6, 30)
SALDO_INICIAL = 58_000.0
VARIACAO_CENARIO = 0.05
HORIZONTE_SIMULADOR = 100
SEMANAS_BASE = 4
CMV_SOBRE_VENDA_SEMANA_ANTERIOR = 0.50
ALIQUOTA_TRIBUTOS_FICTICIA = 0.06  # ficticia: nao representa regime tributario real
RETIRADA_SOBRE_VENDA_MES_ANTERIOR = 0.178  # ficticia: distribuicao aos socios


@dataclass(frozen=True)
class Forma:
    nome: str
    participacao: float
    prazo_dias: int
    taxa: float


FORMAS = (
    Forma("dinheiro", 0.22, 0, 0.0),
    Forma("pix", 0.33, 0, 0.0),
    Forma("debito", 0.20, 1, 0.016),
    Forma("credito", 0.25, 30, 0.034),
)
FATOR_DIA_SEMANA = {0: 0.85, 1: 0.90, 2: 0.92, 3: 0.95, 4: 1.10, 5: 1.30, 6: 1.15}  # segunda=0


# --------------------------------------------------------------------------- dados
def gerar_vendas(rng: np.random.Generator) -> pd.DataFrame:
    dias = pd.date_range(INICIO, FIM, freq="D")
    linhas = []
    for i, dia in enumerate(dias):
        base = 5_800 * (1 + 0.0004 * i) * FATOR_DIA_SEMANA[dia.weekday()]
        if dia.month == 12 and 15 <= dia.day <= 24:
            base *= 1.25
        total = max(base * rng.normal(1.0, 0.07), 0)
        pesos = np.array([f.participacao for f in FORMAS]) * rng.normal(1.0, 0.05, len(FORMAS))
        pesos = pesos / pesos.sum()
        for forma, peso in zip(FORMAS, pesos):
            linhas.append((dia, forma.nome, round(total * peso, 2)))
    return pd.DataFrame(linhas, columns=["data", "forma", "valor"])


def gerar_despesas_fixas(vendas: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Despesas com data conhecida (calendario). Tributos dependem do mes anterior."""
    por_mes = vendas.assign(mes=vendas["data"].dt.to_period("M")).groupby("mes")["valor"].sum()
    linhas = []
    for mes in pd.period_range(INICIO, FIM, freq="M"):
        def dia(d: int) -> pd.Timestamp:
            return pd.Timestamp(mes.year, mes.month, min(d, mes.days_in_month))

        linhas += [
            (dia(5), "aluguel", 6_500.0),
            (dia(5), "folha_pagamento", 22_000.0),
            (dia(20), "adiantamento_folha", 12_000.0),
            (dia(10), "contabilidade", 1_200.0),
            (dia(12), "energia", round(2_800 * rng.normal(1.0, 0.08), 2)),
            (dia(15), "internet_telefone", 450.0),
            (dia(8), "embalagens_limpeza", 4_000.0),
            (dia(25), "retirada_socios", round(por_mes[mes - 1] * RETIRADA_SOBRE_VENDA_MES_ANTERIOR, 2) if (mes - 1) in por_mes.index else 28_000.0),
            (dia(18), "manutencao", 2_000.0),
        ]
        anterior = mes - 1
        if anterior in por_mes.index:
            linhas.append((dia(20), "tributos_estimativa", round(por_mes[anterior] * ALIQUOTA_TRIBUTOS_FICTICIA, 2)))
    despesas = pd.DataFrame(linhas, columns=["data", "categoria", "valor"])
    return despesas[(despesas["data"] >= pd.Timestamp(INICIO)) & (despesas["data"] <= pd.Timestamp(FIM))]


def gerar_compras(vendas: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Compras de mercadoria (terca 55% e sexta 45%) sobre as vendas da semana anterior."""
    diario = vendas.groupby("data")["valor"].sum()
    linhas = []
    for dia in pd.date_range(INICIO, FIM, freq="D"):
        if dia.weekday() not in (1, 4):
            continue
        semana_anterior = diario[(diario.index >= dia - pd.Timedelta(days=9)) & (diario.index < dia - pd.Timedelta(days=2))]
        if semana_anterior.empty:
            continue
        orcamento = semana_anterior.sum() * CMV_SOBRE_VENDA_SEMANA_ANTERIOR * rng.normal(1.0, 0.08)
        parte = 0.55 if dia.weekday() == 1 else 0.45
        linhas.append((dia, "compra_mercadoria", round(orcamento * parte, 2)))
    return pd.DataFrame(linhas, columns=["data", "categoria", "valor"])


# --------------------------------------------------------------------------- modelo
def recebimentos_de(vendas: pd.DataFrame) -> pd.Series:
    """Converte vendas em entradas liquidas de taxa na data de liquidacao."""
    regras = {f.nome: f for f in FORMAS}
    data_liq = vendas["data"] + pd.to_timedelta(vendas["forma"].map(lambda n: regras[n].prazo_dias), unit="D")
    liquido = vendas["valor"] * (1 - vendas["forma"].map(lambda n: regras[n].taxa))
    return liquido.groupby(data_liq).sum()


def serie_diaria(serie: pd.Series, inicio: pd.Timestamp, fim: pd.Timestamp) -> pd.Series:
    return serie.reindex(pd.date_range(inicio, fim, freq="D"), fill_value=0.0)


class Modelo:
    """Mantem os dados realizados e projeta o caixa a partir de uma data de corte."""

    def __init__(self, vendas: pd.DataFrame, despesas: pd.DataFrame, compras: pd.DataFrame) -> None:
        self.vendas, self.despesas, self.compras = vendas, despesas, compras
        ini, fim = pd.Timestamp(INICIO), pd.Timestamp(FIM) + pd.Timedelta(days=130)
        entradas = serie_diaria(recebimentos_de(vendas), ini, fim)
        saidas = serie_diaria(despesas.groupby("data")["valor"].sum().add(compras.groupby("data")["valor"].sum(), fill_value=0), ini, fim)
        self.saldo_real = SALDO_INICIAL + (entradas - saidas).cumsum()
        self.venda_diaria = vendas.groupby("data")["valor"].sum()

    def venda_prevista(self, corte: pd.Timestamp, dia: pd.Timestamp) -> float:
        """Media dos mesmos dias da semana nas ultimas 4 semanas ate o corte."""
        historico = [dia - pd.Timedelta(weeks=k) for k in range(1, 60)]
        historico = [d for d in historico if d <= corte][:SEMANAS_BASE]
        valores = [self.venda_diaria[d] for d in historico if d in self.venda_diaria.index]
        if len(valores) < SEMANAS_BASE:
            raise ValueError(f"Historico insuficiente para prever {dia.date()} (corte {corte.date()})")
        return float(np.mean(valores))

    def _participacao_recente(self, corte: pd.Timestamp) -> dict[str, float]:
        janela = self.vendas[(self.vendas["data"] > corte - pd.Timedelta(days=28)) & (self.vendas["data"] <= corte)]
        total = janela["valor"].sum()
        return (janela.groupby("forma")["valor"].sum() / total).to_dict()

    def _compra_semanal_media(self, corte: pd.Timestamp) -> float:
        janela = self.compras[(self.compras["data"] > corte - pd.Timedelta(days=28)) & (self.compras["data"] <= corte)]
        return float(janela["valor"].sum() / SEMANAS_BASE)

    def _despesas_calendario(self, corte: pd.Timestamp, dia: pd.Timestamp) -> float:
        """Despesas fixas conhecidas; tributos usam o mes anterior (ou a media recente, se incompleto)."""
        total = 0.0
        efetivas = self.despesas[self.despesas["data"] == dia]
        for _, linha in efetivas.iterrows():
            if linha["categoria"] == "energia":
                recentes = self.despesas[(self.despesas["categoria"] == "energia") & (self.despesas["data"] <= corte)]
                total += float(recentes["valor"].iloc[-1]) if not recentes.empty else float(linha["valor"])
            elif linha["categoria"] == "tributos_estimativa":
                mes_ant = (dia - pd.DateOffset(months=1)).to_period("M")
                base = self.venda_diaria[(self.venda_diaria.index.to_period("M") == mes_ant) & (self.venda_diaria.index <= corte)]
                completo = len(base) == mes_ant.days_in_month
                valor_base = base.sum() if completo else self.venda_diaria[self.venda_diaria.index <= corte].tail(28).mean() * mes_ant.days_in_month
                total += float(valor_base * ALIQUOTA_TRIBUTOS_FICTICIA)
            else:
                total += float(linha["valor"])
        return total

    def projetar(self, corte: pd.Timestamp, horizonte: int, fator_venda: float = 1.0) -> pd.Series:
        """Saldo projetado dia a dia depois do corte (cenario definido por fator_venda)."""
        datas = pd.date_range(corte + pd.Timedelta(days=1), periods=horizonte, freq="D")
        if datas[-1] > pd.Timestamp(FIM):
            raise ValueError(f"Horizonte ultrapassa o calendario de despesas conhecido ({FIM}): corte {corte.date()}, horizonte {horizonte} dias")
        # 1) recebiveis de vendas ja realizadas ate o corte (pipeline conhecido)
        conhecidas = self.vendas[self.vendas["data"] <= corte]
        entradas = serie_diaria(recebimentos_de(conhecidas), datas[0], datas[-1])
        # 2) recebiveis de vendas previstas
        participacao = self._participacao_recente(corte)
        linhas = []
        for dia in datas:
            total = self.venda_prevista(corte, dia) * fator_venda
            for forma, parte in participacao.items():
                linhas.append((dia, forma, total * parte))
        projetadas = pd.DataFrame(linhas, columns=["data", "forma", "valor"])
        entradas = entradas.add(serie_diaria(recebimentos_de(projetadas), datas[0], datas[-1]), fill_value=0.0)
        # 3) saidas: calendario + compras previstas
        compra_semana = self._compra_semanal_media(corte)
        saidas = pd.Series(0.0, index=datas)
        for dia in datas:
            saidas[dia] += self._despesas_calendario(corte, dia)
            if dia.weekday() == 1:
                saidas[dia] += compra_semana * 0.55
            elif dia.weekday() == 4:
                saidas[dia] += compra_semana * 0.45
        return self.saldo_real[corte] + (entradas - saidas).cumsum()


# --------------------------------------------------------------------------- backtest
def executar_backtest(modelo: Modelo) -> pd.DataFrame:
    domingos = pd.date_range("2025-04-06", "2026-06-21", freq="W-SUN")
    linhas = []
    for corte in domingos:
        semana = pd.date_range(corte + pd.Timedelta(days=1), periods=7, freq="D")
        previsto = sum(modelo.venda_prevista(corte, d) for d in semana)
        real = float(modelo.venda_diaria[semana].sum())
        fim = semana[-1]
        proj = {nome: modelo.projetar(corte, 7, fator) for nome, fator in
                (("caut", 1 - VARIACAO_CENARIO), ("prov", 1.0), ("otim", 1 + VARIACAO_CENARIO))}
        linhas.append(
            {
                "corte": corte, "venda_prevista": previsto, "venda_real": real,
                "saldo_prov_fim": proj["prov"][fim], "saldo_caut_fim": proj["caut"][fim], "saldo_otim_fim": proj["otim"][fim],
                "saldo_real_fim": float(modelo.saldo_real[fim]),
                "menor_saldo_caut": float(proj["caut"].min()), "menor_saldo_real": float(modelo.saldo_real[semana].min()),
            }
        )
    return pd.DataFrame(linhas)


def calcular_metricas(bt: pd.DataFrame, modelo: Modelo) -> dict:
    wape_sem = float((bt["venda_prevista"] - bt["venda_real"]).abs().sum() / bt["venda_real"].sum())
    erro_saldo = (bt["saldo_prov_fim"] - bt["saldo_real_fim"])
    dentro = ((bt["saldo_real_fim"] >= bt["saldo_caut_fim"]) & (bt["saldo_real_fim"] <= bt["saldo_otim_fim"])).mean()
    # WAPE diario sobre todos os dias do backtest
    erros, reais = [], []
    for corte in bt["corte"]:
        for d in pd.date_range(corte + pd.Timedelta(days=1), periods=7, freq="D"):
            erros.append(abs(modelo.venda_prevista(corte, d) - modelo.venda_diaria[d]))
            reais.append(modelo.venda_diaria[d])
    wape_dia = float(sum(erros) / sum(reais))
    alerta = bt["menor_saldo_caut"] < 0
    real_neg = bt["menor_saldo_real"] < 0
    return {
        "periodo_backtest": [str(bt["corte"].min().date()), str(bt["corte"].max().date())],
        "semanas_avaliadas": int(len(bt)),
        "wape_vendas_semanal": round(wape_sem, 4),
        "wape_vendas_diario": round(wape_dia, 4),
        "acerto_previsao_semanal": round(1 - wape_sem, 4),
        "erro_medio_absoluto_saldo_fim_semana_brl": round(float(erro_saldo.abs().mean()), 2),
        "erro_saldo_sobre_venda_semanal_media": round(float(erro_saldo.abs().mean() / bt["venda_real"].mean()), 4),
        "vies_saldo_fim_semana_brl": round(float(erro_saldo.mean()), 2),
        "cobertura_faixa_cenarios": round(float(dentro), 4),
        "semanas_com_alerta_saldo_negativo": int(alerta.sum()),
        "semanas_com_saldo_negativo_real": int(real_neg.sum()),
        "alertas_corretos": int((alerta & real_neg).sum()),
        "precisao_alerta": round(float((alerta & real_neg).sum() / alerta.sum()), 4) if alerta.sum() else None,
        "revocacao_alerta": round(float((alerta & real_neg).sum() / real_neg.sum()), 4) if real_neg.sum() else None,
    }


# --------------------------------------------------------------------------- simulador
def simular_compra(modelo: Modelo, corte: pd.Timestamp, valor: float, parcelas: int, juros_mes: float, horizonte: int = 100) -> dict:
    base = modelo.projetar(corte, horizonte)
    inicio = corte + pd.Timedelta(days=3)
    a_vista = base.copy()
    a_vista[a_vista.index >= inicio] -= valor
    parcelado = base.copy()
    parcela = valor * (1 + juros_mes) ** parcelas * juros_mes / ((1 + juros_mes) ** parcelas - 1) if juros_mes else valor / parcelas
    for k in range(1, parcelas + 1):
        venc = inicio + pd.Timedelta(days=30 * k)
        parcelado[parcelado.index >= venc] -= parcela
    colchao = max(500.0, 0.10 * valor)

    def resumo(serie: pd.Series) -> dict:
        return {"menor_saldo": round(float(serie.min()), 2), "dias_abaixo_colchao": int((serie < colchao).sum()), "dias_negativos": int((serie < 0).sum())}

    r_vista, r_parc = resumo(a_vista), resumo(parcelado)
    custo_extra = parcela * parcelas - valor
    if r_vista["dias_abaixo_colchao"] == 0:
        veredito = "À vista: o caixa suporta a compra com folga no período projetado."
    elif r_parc["dias_abaixo_colchao"] == 0:
        veredito = "Parcelar: à vista aperta o caixa e o parcelado não."
    else:
        menor = "à vista" if r_vista["menor_saldo"] >= r_parc["menor_saldo"] else "parcelado"
        veredito = f"As duas opções apertam o caixa; a que aperta menos é {menor}."
    return {"a_vista": a_vista, "parcelado": parcelado, "colchao": colchao, "parcela": parcela, "custo_extra_juros": custo_extra,
            "resumo_a_vista": r_vista, "resumo_parcelado": r_parc, "veredito": veredito, "inicio": inicio}


# --------------------------------------------------------------------------- graficos
def _formatar_datas(ax) -> None:
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=0, interval=2))
    ax.grid(axis="y")


def grafico_fluxo(modelo: Modelo, corte: pd.Timestamp, saida: Path) -> dict:
    h = 28
    caut, prov, otim = (modelo.projetar(corte, h, f) for f in (1 - VARIACAO_CENARIO, 1.0, 1 + VARIACAO_CENARIO))
    passado = modelo.saldo_real[corte - pd.Timedelta(days=45): corte]
    fig, ax = plt.subplots(figsize=(11, 5.6))
    ax.plot(passado.index, passado.values, color=PALETA["tinta"], lw=2.2, label="Saldo realizado")
    ax.fill_between(prov.index, caut.values, otim.values, color=PALETA["mel_claro"], label="Faixa cauteloso a otimista (±5% nas vendas)")
    ax.plot(prov.index, prov.values, color=PALETA["mel"], lw=2.4, label="Saldo projetado (provável)")
    ax.plot(caut.index, caut.values, color=PALETA["mel"], lw=1, ls="--")
    ax.plot(otim.index, otim.values, color=PALETA["mel"], lw=1, ls="--")
    ax.axhline(0, color=PALETA["vermelho"], lw=1.2)
    ax.axvline(corte, color=PALETA["cinza"], lw=1, ls=":")
    ax.set_ylim(-12_000, None)
    ax.text(corte, ax.get_ylim()[1], " hoje", color=PALETA["texto_suave"], va="top", fontsize=10)
    menor_data = caut.idxmin()
    ax.annotate(f"Menor saldo (cauteloso)\n{brl(caut.min())} em {menor_data:%d/%m}", xy=(menor_data, caut.min()),
                xytext=(menor_data - pd.Timedelta(days=13), -9_500), fontsize=10, color=PALETA["tinta"], va="center",
                arrowprops={"arrowstyle": "->", "color": PALETA["texto_suave"]})
    ax.set_title("Fluxo de caixa projetado: 28 dias à frente, três cenários")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v / 1000:.0f} mil")
    ax.set_ylabel("Saldo (R$)")
    _formatar_datas(ax)
    ax.legend(loc="upper left", fontsize=9.5)
    salvar_figura(fig, saida)
    return {"menor_saldo_cauteloso": float(caut.min()), "data_menor_saldo": str(menor_data.date()),
            "menor_saldo_provavel": float(prov.min()), "menor_saldo_otimista": float(otim.min())}


def grafico_previsao(bt: pd.DataFrame, metricas: dict, saida: Path) -> None:
    ultimas = bt.tail(26)
    x = np.arange(len(ultimas))
    fig, ax = plt.subplots(figsize=(11, 5.2))
    ax.bar(x, ultimas["venda_real"], color=PALETA["cinza"], width=0.65, label="Vendas realizadas na semana")
    ax.plot(x, ultimas["venda_prevista"], color=PALETA["mel"], marker="o", lw=2, label="Previsão feita no domingo anterior")
    ax.set_xticks(x[::2], [f"{d:%d/%m}" for d in ultimas["corte"] + pd.Timedelta(days=1)][::2], rotation=0)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v / 1000:.0f} mil")
    ax.set_title(f"Previsão x realizado (26 semanas): erro semanal médio de {pct(metricas['wape_vendas_semanal'])}")
    ax.set_ylabel("Vendas da semana (R$)")
    ax.grid(axis="y")
    ax.legend(loc="upper left")
    salvar_figura(fig, saida)


def grafico_erro_saldo(bt: pd.DataFrame, metricas: dict, saida: Path) -> None:
    erro = bt["saldo_prov_fim"] - bt["saldo_real_fim"]
    fig, ax = plt.subplots(figsize=(11, 4.8))
    cores = np.where(erro >= 0, PALETA["azul"], PALETA["vermelho"])
    ax.bar(bt["corte"] + pd.Timedelta(days=7), erro, color=cores, width=5)
    ax.axhline(0, color=PALETA["tinta"], lw=1)
    ax.set_title(f"Erro do saldo projetado no fim da semana: média absoluta de {brl(metricas['erro_medio_absoluto_saldo_fim_semana_brl'])}")
    ax.set_ylabel("Projetado − realizado (R$)")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v / 1000:.0f} mil")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%y"))
    ax.text(0.99, 0.95, "azul: projetou saldo maior que o real\nvermelho: projetou menor", transform=ax.transAxes, ha="right", va="top", fontsize=9, color=PALETA["texto_suave"])
    ax.grid(axis="y")
    salvar_figura(fig, saida)


def grafico_simulador(sim: dict, valor: float, parcelas: int, saida: Path) -> None:
    fig, ax = plt.subplots(figsize=(11, 5.2))
    ax.plot(sim["a_vista"].index, sim["a_vista"].values, color=PALETA["vermelho"], lw=2.2, label=f"À vista ({brl(valor)})")
    ax.plot(sim["parcelado"].index, sim["parcelado"].values, color=PALETA["azul"], lw=2.2, label=f"Parcelado em {parcelas}x de {brl(sim['parcela'])}")
    ax.axhline(sim["colchao"], color=PALETA["verde"], lw=1.2, ls="--", label=f"Colchão mínimo ({brl(sim['colchao'])})")
    ax.axhline(0, color=PALETA["tinta"], lw=1)
    ax.set_title("Simulador de compra: impacto no saldo projetado (100 dias)")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v / 1000:.0f} mil")
    ax.set_ylabel("Saldo (R$)")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.grid(axis="y")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=3, fontsize=9.5)
    ax.text(0.99, 0.04, sim["veredito"], transform=ax.transAxes, ha="right", fontsize=10, color=PALETA["tinta"],
            bbox={"boxstyle": "round,pad=0.4", "fc": PALETA["mel_claro"], "ec": "none"})
    salvar_figura(fig, saida)


# --------------------------------------------------------------------------- principal
def main() -> dict:
    aplicar_estilo()
    rng = np.random.default_rng(SEMENTE)
    vendas = gerar_vendas(rng)
    despesas = gerar_despesas_fixas(vendas, rng)
    compras = gerar_compras(vendas, rng)

    dados = RAIZ / "dados"
    dados.mkdir(exist_ok=True)
    vendas.to_csv(dados / "vendas_por_forma_pagamento.csv", index=False)
    despesas.to_csv(dados / "despesas_calendario.csv", index=False)
    compras.to_csv(dados / "compras_mercadoria.csv", index=False)
    pd.DataFrame([vars(f) for f in FORMAS]).to_csv(dados / "formas_pagamento.csv", index=False)

    modelo = Modelo(vendas, despesas, compras)
    bt = executar_backtest(modelo)
    bt.to_csv(RAIZ / "resultados" / "backtest_semanal.csv", index=False)
    metricas = calcular_metricas(bt, modelo)

    # data de demonstracao: entre as 8 ultimas semanas, a de menor saldo cauteloso projetado (28 dias)
    limite_fluxo = pd.Timestamp(FIM) - pd.Timedelta(days=28)
    candidatos = [c for c in bt["corte"] if c <= limite_fluxo][-8:]
    corte_demo = min(candidatos, key=lambda c: modelo.projetar(c, 28, 1 - VARIACAO_CENARIO).min())
    img = RAIZ / "imagens"
    destaque = grafico_fluxo(modelo, corte_demo, img / "fluxo_projetado_28_dias.png")
    grafico_previsao(bt, metricas, img / "previsao_vs_realizado.png")
    grafico_erro_saldo(bt, metricas, img / "erro_saldo_fim_semana.png")

    valor, parcelas, juros = 9_000.0, 3, 0.02
    limite_sim = pd.Timestamp(FIM) - pd.Timedelta(days=HORIZONTE_SIMULADOR)
    # A data do simulador e escolhida entre as semanas elegiveis para ilustrar um caso em que a decisao MUDA
    # (a vista aperta o caixa e o parcelado nao). Se nenhuma data servir, usa a de menor saldo cauteloso.
    cortes_sim = [c for c in bt["corte"] if c <= limite_sim]
    simulacoes = {c: simular_compra(modelo, c, valor, parcelas, juros, HORIZONTE_SIMULADOR) for c in cortes_sim}
    onde_muda = [c for c, s in simulacoes.items() if s["veredito"].startswith("Parcelar")]
    corte_sim = max(onde_muda, key=lambda c: simulacoes[c]["resumo_a_vista"]["dias_abaixo_colchao"]) if onde_muda else min(
        cortes_sim, key=lambda c: modelo.projetar(c, 28, 1 - VARIACAO_CENARIO).min())
    sim = simulacoes[corte_sim]
    grafico_simulador(sim, valor, parcelas, img / "simulador_compra.png")

    resultado = {
        "aviso": "Dados sintéticos gerados com semente fixa; não representam empresa real.",
        "metricas_backtest": metricas,
        "data_demonstracao": str(corte_demo.date()),
        "data_demonstracao_simulador": str(corte_sim.date()),
        "destaque_fluxo": destaque,
        "simulador": {
            "valor_compra": valor, "parcelas": parcelas, "juros_ao_mes": juros, "parcela": round(sim["parcela"], 2),
            "custo_extra_juros": round(sim["custo_extra_juros"], 2), "colchao": sim["colchao"],
            "a_vista": sim["resumo_a_vista"], "parcelado": sim["resumo_parcelado"], "veredito": sim["veredito"],
        },
        "como_medir": "Backtest semanal: no domingo, prevê a semana seguinte com os dados disponíveis até aquele dia e compara com o realizado.",
    }
    gravar_json(RAIZ / "resultados" / "metricas.json", resultado)
    return resultado


if __name__ == "__main__":
    r = main()
    m = r["metricas_backtest"]
    print(f"Semanas avaliadas: {m['semanas_avaliadas']}")
    print(f"Erro semanal de vendas (WAPE): {pct(m['wape_vendas_semanal'])}")
    print(f"Erro diário de vendas (WAPE): {pct(m['wape_vendas_diario'])}")
    print(f"Erro médio do saldo no fim da semana: {brl(m['erro_medio_absoluto_saldo_fim_semana_brl'])}")
    print(f"Cobertura da faixa de cenários: {pct(m['cobertura_faixa_cenarios'])}")
    print(f"Alertas de saldo negativo: {m['semanas_com_alerta_saldo_negativo']} (corretos: {m['alertas_corretos']}; reais: {m['semanas_com_saldo_negativo_real']})")
    print(f"Simulador: {r['simulador']['veredito']}")
