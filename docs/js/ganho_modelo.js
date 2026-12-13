/* Modelo do ganho de tempo na conferencia de notas fiscais (sem DOM).
 * Os percentuais por situacao vem de modulos/nota_fiscal/resultados/metricas.json (medidos, dados sinteticos).
 * Os tempos por acao sao PREMISSAS ajustaveis pelo visitante: nao foram cronometrados. */
(function (raiz) {
  'use strict';

  // Medido (sugestoes_exibidas em metricas.json). A soma e 1.
  const MEDIDO = { pre: 0.8664, opcoes: 0.0698, sem: 0.0638, precisao: 0.999, notas: 120, itens: 1175 };

  // Premissas iniciais (estimativas, nao medicoes).
  const PADRAO = { notasMes: 120, itensNota: MEDIDO.itens / MEDIDO.notas, segManual: 40, segConfirmar: 5, segOpcoes: 20 };

  function validar(p) {
    for (const k of ['notasMes', 'itensNota', 'segManual', 'segConfirmar', 'segOpcoes']) {
      if (typeof p[k] !== 'number' || !isFinite(p[k]) || p[k] < 0) throw new RangeError(k + ' deve ser um numero maior ou igual a zero');
    }
    if (p.itensNota === 0 || p.segManual === 0) throw new RangeError('itensNota e segManual devem ser maiores que zero');
  }

  /* Tempo por item, em segundos, com e sem a sugestao da IA.
   * - pre-preenchido: a pessoa so confirma; se a sugestao estava errada (1 - precisao), refaz o item na mao.
   * - ambiguo: a pessoa escolhe entre as opcoes mostradas.
   * - sem sugestao: igual ao trabalho manual. */
  function ganho(premissas, medido) {
    const p = Object.assign({}, PADRAO, premissas), m = Object.assign({}, MEDIDO, medido);
    validar(p);
    const soma = m.pre + m.opcoes + m.sem;
    if (Math.abs(soma - 1) > 0.001) throw new RangeError('os percentuais medidos devem somar 1');
    const parcelas = {
      pre: m.pre * (p.segConfirmar + (1 - m.precisao) * p.segManual),
      opcoes: m.opcoes * p.segOpcoes,
      sem: m.sem * p.segManual
    };
    const segItemIA = parcelas.pre + parcelas.opcoes + parcelas.sem;
    const segNotaManual = p.itensNota * p.segManual, segNotaIA = p.itensNota * segItemIA;
    const horasManual = p.notasMes * segNotaManual / 3600, horasIA = p.notasMes * segNotaIA / 3600;
    return {
      segItemManual: p.segManual, segItemIA: segItemIA, parcelas: parcelas,
      segNotaManual: segNotaManual, segNotaIA: segNotaIA,
      horasMesManual: horasManual, horasMesIA: horasIA, horasEconomizadas: horasManual - horasIA,
      reducao: 1 - segItemIA / p.segManual
    };
  }

  const api = { MEDIDO: MEDIDO, PADRAO: PADRAO, ganho: ganho };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else raiz.GanhoModelo = api;
})(typeof window !== 'undefined' ? window : globalThis);
