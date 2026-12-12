"""Regras de custo e preco de venda a partir dos itens da nota fiscal.

Principios (os mesmos do modulo de nota fiscal):
  * o custo vem da NOTA (preco da embalagem / unidades por embalagem), nunca de IA;
  * o preco de venda e uma PROPOSTA calculada pela margem da categoria; quem grava e o operador;
  * variacao de custo fora do esperado nao vira reajuste automatico: vira "revisar custo",
    porque na pratica quase sempre e erro de embalagem (ex.: caixa com 12 lancada como unidade);
  * dinheiro em Decimal (sem erro de ponto flutuante) e arredondamento comercial explicito.

Sem dependencias externas. Todas as funcoes sao puras (nao leem nem gravam nada).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal

CENTAVO = Decimal("0.01")
LIMITE_CUSTO_ATIPICO = Decimal("0.40")  # |variacao| acima disso: revisar a nota antes de mexer em preco


class ErroDeRegra(ValueError):
    """Entrada invalida para uma regra de precificacao (mensagem em portugues, pronta para a tela)."""


@dataclass(frozen=True)
class RegraCategoria:
    nome: str
    margem_alvo: Decimal       # ex.: Decimal("0.38") = 38% do preco de venda
    margem_minima: Decimal     # abaixo disso o item entra como "reajustar"
    taxa_variavel: Decimal = Decimal("0.0")  # impostos sobre venda + taxa media de cartao, em % do preco

    def __post_init__(self) -> None:
        if not (Decimal("0") <= self.margem_minima <= self.margem_alvo < Decimal("1")):
            raise ErroDeRegra(f"{self.nome}: use 0 <= margem minima <= margem alvo < 1")
        if self.margem_alvo + self.taxa_variavel >= Decimal("1"):
            raise ErroDeRegra(f"{self.nome}: margem alvo + taxas variaveis precisa ser menor que 100%")


def _dec(valor) -> Decimal:
    return valor if isinstance(valor, Decimal) else Decimal(str(valor))


def custo_unitario(preco_embalagem, unidades_por_embalagem: int) -> Decimal:
    """Custo de 1 unidade de venda a partir do preco da embalagem da nota."""
    preco = _dec(preco_embalagem)
    if preco <= 0:
        raise ErroDeRegra("O preco da embalagem na nota precisa ser maior que zero.")
    if unidades_por_embalagem < 1:
        raise ErroDeRegra("Informe quantas unidades vem na embalagem (minimo 1).")
    return (preco / unidades_por_embalagem).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def arredondar_comercial(preco: Decimal, final: Decimal = Decimal("0.90")) -> Decimal:
    """Arredonda PARA CIMA ate o proximo preco terminado em ,90 (nunca vende abaixo do calculado)."""
    inteiro = preco.to_integral_value(rounding=ROUND_CEILING)
    candidato = (inteiro - 1) + final
    if candidato < preco:
        candidato = inteiro + final
    return candidato.quantize(CENTAVO)


def preco_sugerido(custo: Decimal, regra: RegraCategoria, comercial: bool = True) -> Decimal:
    """preco = custo / (1 - margem alvo - taxas variaveis)."""
    custo = _dec(custo)
    if custo <= 0:
        raise ErroDeRegra("O custo precisa ser maior que zero para sugerir preco.")
    bruto = custo / (Decimal("1") - regra.margem_alvo - regra.taxa_variavel)
    return arredondar_comercial(bruto) if comercial else bruto.quantize(CENTAVO, rounding=ROUND_HALF_UP)


def margem_real(preco, custo, taxa_variavel=Decimal("0")) -> Decimal:
    """Margem de contribuicao sobre o preco: (preco - custo - taxas) / preco."""
    preco, custo, taxa = _dec(preco), _dec(custo), _dec(taxa_variavel)
    if preco <= 0:
        raise ErroDeRegra("O preco de venda precisa ser maior que zero.")
    return ((preco - custo - preco * taxa) / preco).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def custo_vigente(historico: list[tuple[date, Decimal]], modo: str = "ultimo") -> Decimal:
    """Custo usado no calculo. 'ultimo' = ultima nota; 'media3' = media das 3 ultimas notas."""
    if not historico:
        raise ErroDeRegra("Produto sem historico de custo.")
    ordenado = sorted(historico, key=lambda x: x[0])
    if modo == "ultimo":
        return _dec(ordenado[-1][1])
    if modo == "media3":
        ultimos = [_dec(c) for _, c in ordenado[-3:]]
        return (sum(ultimos) / len(ultimos)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    raise ErroDeRegra("Modo de custo desconhecido: use 'ultimo' ou 'media3'.")


@dataclass(frozen=True)
class Proposta:
    produto: str
    custo_anterior: Decimal
    custo_novo: Decimal
    variacao_custo: Decimal
    preco_atual: Decimal
    margem_atual: Decimal
    preco_sugerido: Decimal
    margem_com_sugerido: Decimal
    status: str   # manter | revisar_custo | reajustar | acompanhar
    motivo: str


def propor(produto: str, custo_anterior, custo_novo, preco_atual, regra: RegraCategoria) -> Proposta:
    """Gera a proposta para um item da nota. NUNCA grava nada: o operador confirma na tela."""
    c0, c1, p0 = _dec(custo_anterior), _dec(custo_novo), _dec(preco_atual)
    variacao = ((c1 - c0) / c0).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP) if c0 > 0 else Decimal("0")
    sugerido = preco_sugerido(c1, regra)
    m_atual = margem_real(p0, c1, regra.taxa_variavel)
    m_sug = margem_real(sugerido, c1, regra.taxa_variavel)

    if abs(variacao) > LIMITE_CUSTO_ATIPICO:
        status, motivo = "revisar_custo", f"Custo variou {variacao:+.0%}: confira unidades por embalagem na nota antes de alterar preco."
    elif m_atual < regra.margem_minima:
        status, motivo = "reajustar", f"Margem {m_atual:.1%} abaixo do minimo da categoria ({regra.margem_minima:.0%})."
    elif m_atual < regra.margem_alvo - Decimal("0.02"):
        status, motivo = "acompanhar", f"Margem {m_atual:.1%} acima do minimo, mas abaixo da meta ({regra.margem_alvo:.0%})."
    else:
        status, motivo = "manter", "Margem dentro da meta."
    return Proposta(produto, c0, c1, variacao, p0, m_atual, sugerido, m_sug, status, motivo)
