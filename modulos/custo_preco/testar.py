"""Testes das regras de precificacao. Uso: python -m pytest modulos/custo_preco -q"""
from datetime import date
from decimal import Decimal

import pytest

from precificacao import (ErroDeRegra, RegraCategoria, arredondar_comercial, custo_unitario, custo_vigente, margem_real,
                          preco_sugerido, propor)

REGRA = RegraCategoria("Mercearia", Decimal("0.35"), Decimal("0.25"), Decimal("0.05"))


def test_custo_unitario_divide_pela_embalagem():
    assert custo_unitario("24.00", 12) == Decimal("2.0000")


def test_custo_unitario_rejeita_zero():
    with pytest.raises(ErroDeRegra):
        custo_unitario("0", 12)
    with pytest.raises(ErroDeRegra):
        custo_unitario("10", 0)


def test_arredondamento_comercial_nunca_reduz():
    assert arredondar_comercial(Decimal("4.12")) == Decimal("4.90")
    assert arredondar_comercial(Decimal("4.90")) == Decimal("4.90")
    assert arredondar_comercial(Decimal("4.91")) == Decimal("5.90")


def test_preco_sugerido_respeita_a_margem_alvo():
    custo = Decimal("3.00")
    preco = preco_sugerido(custo, REGRA)
    assert margem_real(preco, custo, REGRA.taxa_variavel) >= REGRA.margem_alvo


def test_regra_invalida():
    with pytest.raises(ErroDeRegra):
        RegraCategoria("x", Decimal("0.20"), Decimal("0.30"))
    with pytest.raises(ErroDeRegra):
        RegraCategoria("x", Decimal("0.60"), Decimal("0.30"), Decimal("0.40"))


def test_custo_atipico_nao_vira_reajuste():
    p = propor("Item", "2.00", "5.00", "3.90", REGRA)
    assert p.status == "revisar_custo"


def test_margem_abaixo_do_minimo_pede_reajuste():
    # custo 2,50 -> 2,90 (+16%); margem com preco 3,90 = (3,90 - 2,90 - 5%) / 3,90 = 20,6% < 25%
    p = propor("Item", "2.50", "2.90", "3.90", REGRA)
    assert p.status == "reajustar" and p.preco_sugerido > p.preco_atual


def test_margem_acima_do_minimo_mas_abaixo_da_meta_so_acompanha():
    p = propor("Item", "2.00", "2.60", "3.90", REGRA)  # margem 28,3%: entre minimo (25%) e meta (35%)
    assert p.status == "acompanhar"


def test_margem_dentro_da_meta_mantem():
    custo = Decimal("2.00")
    p = propor("Item", custo, custo, preco_sugerido(custo, REGRA), REGRA)
    assert p.status == "manter"


def test_custo_vigente_modos():
    h = [(date(2026, 1, 1), Decimal("1")), (date(2026, 2, 1), Decimal("2")), (date(2026, 3, 1), Decimal("6"))]
    assert custo_vigente(h) == Decimal("6")
    assert custo_vigente(h, "media3") == Decimal("3.0000")
    with pytest.raises(ErroDeRegra):
        custo_vigente([])
