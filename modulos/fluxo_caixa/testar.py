"""Testes do modulo de fluxo de caixa. Uso: python -m pytest modulos/fluxo_caixa -q

O teste mais importante e o de VAZAMENTO DE FUTURO: a projecao feita numa data de corte nao pode mudar
se os dados posteriores ao corte forem alterados. Sem isso o backtest mediria o futuro, nao a previsao.
"""
import numpy as np
import pandas as pd
import pytest

from executar import FIM, INICIO, VARIACAO_CENARIO, Modelo, gerar_compras, gerar_despesas_fixas, gerar_vendas, simular_compra


@pytest.fixture(scope="module")
def dados():
    rng = np.random.default_rng(123)
    vendas = gerar_vendas(rng)
    return vendas, gerar_despesas_fixas(vendas, rng), gerar_compras(vendas, rng)


CORTE = pd.Timestamp("2026-02-01")


def test_cenarios_estao_em_ordem(dados):
    m = Modelo(*dados)
    cau, prov, oti = (m.projetar(CORTE, 28, f) for f in (1 - VARIACAO_CENARIO, 1.0, 1 + VARIACAO_CENARIO))
    assert (cau <= prov + 1e-6).all() and (prov <= oti + 1e-6).all()


def test_projecao_nao_usa_dados_do_futuro(dados):
    vendas, despesas, compras = dados
    base = Modelo(vendas, despesas, compras).projetar(CORTE, 28)
    alteradas = vendas.copy()
    alteradas.loc[alteradas["data"] > CORTE, "valor"] *= 10
    outra = Modelo(alteradas, despesas, compras).projetar(CORTE, 28)
    pd.testing.assert_series_equal(base, outra, check_exact=False, rtol=1e-9)


def test_horizonte_alem_do_calendario_levanta_erro_claro(dados):
    m = Modelo(*dados)
    with pytest.raises(ValueError, match="calend"):
        m.projetar(pd.Timestamp(FIM) - pd.Timedelta(days=5), 28)


def test_historico_insuficiente_levanta_erro_claro(dados):
    m = Modelo(*dados)
    with pytest.raises(ValueError, match="Historico insuficiente"):
        m.projetar(pd.Timestamp(INICIO) + pd.Timedelta(days=10), 7)


def test_simulador_parcelar_nunca_custa_menos_que_o_valor(dados):
    m = Modelo(*dados)
    s = simular_compra(m, CORTE, 5_000.0, 3, 0.02, 100)
    assert s["parcela"] * 3 >= 5_000.0 and s["custo_extra_juros"] >= 0


def test_simulador_em_javascript_igual_ao_python():
    """A pagina interativa reescreve simular_compra em JavaScript; este teste roda a comparacao (20 casos) se houver Node."""
    import shutil
    import subprocess
    from pathlib import Path
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js nao encontrado")
    raiz = Path(__file__).resolve().parents[2]
    r = subprocess.run([node, str(raiz / "docs" / "js" / "testar_js.js")], capture_output=True, text=True, cwd=raiz)
    assert r.returncode == 0, r.stdout + r.stderr
