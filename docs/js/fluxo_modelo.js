/* Logica pura do simulador de compra e do resumo de cenarios (sem DOM).
 * Reproduz modulos/fluxo_caixa/executar.py::simular_compra; testar_js.js confere contra o Python. */
(function (raiz) {
  'use strict';

  function parcelaPrice(valor, parcelas, jurosMes) {
    if (!(valor > 0) || !Number.isInteger(parcelas) || parcelas < 1) throw new RangeError('valor ou parcelas invalidos');
    if (!(jurosMes >= 0)) throw new RangeError('juros nao pode ser negativo');
    if (jurosMes === 0) return valor / parcelas;
    const f = Math.pow(1 + jurosMes, parcelas);
    return valor * f * jurosMes / (f - 1);
  }

  function resumo(serie, colchao) {
    let menor = Infinity, abaixo = 0, negativos = 0, diaMenor = 0;
    serie.forEach(function (v, i) {
      if (v < menor) { menor = v; diaMenor = i; }
      if (v < colchao) abaixo++;
      if (v < 0) negativos++;
    });
    return { menor_saldo: Math.round(menor * 100) / 100, dias_abaixo_colchao: abaixo, dias_negativos: negativos, dia_menor: diaMenor };
  }

  /* base100[i] = saldo projetado em corte + (i+1) dias. A compra comeca em corte+3 dias (indice 2);
   * a k-esima parcela vence 30*k dias depois. */
  function simularCompra(base100, valor, parcelas, jurosMes) {
    const parcela = parcelaPrice(valor, parcelas, jurosMes);
    const inicio = 2;
    const aVista = base100.map(function (v, i) { return i >= inicio ? v - valor : v; });
    const parcelado = base100.slice();
    for (let k = 1; k <= parcelas; k++) {
      const venc = inicio + 30 * k;
      for (let i = venc; i < parcelado.length; i++) parcelado[i] -= parcela;
    }
    const colchao = Math.max(500, 0.10 * valor);
    const rv = resumo(aVista, colchao), rp = resumo(parcelado, colchao);
    let veredito;
    if (rv.dias_abaixo_colchao === 0) veredito = 'À vista: o caixa suporta a compra com folga no período projetado.';
    else if (rp.dias_abaixo_colchao === 0) veredito = 'Parcelar: à vista aperta o caixa e o parcelado não.';
    else veredito = 'As duas opções apertam o caixa; a que aperta menos é ' + (rv.menor_saldo >= rp.menor_saldo ? 'à vista' : 'parcelado') + '.';
    return { aVista: aVista, parcelado: parcelado, parcela: parcela, custoExtra: parcela * parcelas - valor, colchao: colchao, resumoAVista: rv, resumoParcelado: rp, veredito: veredito };
  }

  /* Situacao no estilo semaforo: vermelho se o provavel fica negativo; amarelo se so o cauteloso; verde se nenhum. */
  function situacao(provavel, cauteloso) {
    const min = function (s) { return Math.min.apply(null, s); };
    if (min(provavel) < 0) return 'vermelho';
    if (min(cauteloso) < 0) return 'amarelo';
    return 'verde';
  }

  const api = { parcelaPrice: parcelaPrice, resumo: resumo, simularCompra: simularCompra, situacao: situacao };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else raiz.FluxoModelo = api;
})(typeof window !== 'undefined' ? window : globalThis);
