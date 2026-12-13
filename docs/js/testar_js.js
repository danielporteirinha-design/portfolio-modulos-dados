/* Confere o modelo de ganho de tempo em JavaScript.
 * Uso: node docs/js/testar_js.js */
const fs = require('fs'), path = require('path'), assert = require('assert');
const raiz = path.resolve(__dirname, '..', '..');
const perto = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, msg + ': js=' + a + ' esperado=' + b);

// Ganho de tempo (nota fiscal): conferencia por calculo manual independente.
const G = require('./ganho_modelo.js');
{
  const r = G.ganho({ notasMes: 100, itensNota: 10, segManual: 40, segConfirmar: 5, segOpcoes: 20 });
  const esperado = 0.8664 * (5 + 0.001 * 40) + 0.0698 * 20 + 0.0638 * 40;  // = 8.2 s por item aprox.
  perto(r.segItemIA, esperado, 1e-9, 'ganho seg por item');
  perto(r.horasMesManual, 100 * 10 * 40 / 3600, 1e-9, 'ganho horas manual');
  perto(r.horasEconomizadas, r.horasMesManual - r.horasMesIA, 1e-9, 'ganho horas economizadas');
  perto(r.reducao, 1 - esperado / 40, 1e-9, 'ganho reducao');
  const igual = G.ganho({ segConfirmar: 40, segOpcoes: 40, segManual: 40 }, { precisao: 1 });  // sem ganho se tudo leva o mesmo tempo
  perto(igual.reducao, 0, 1e-9, 'ganho nulo quando tudo leva o mesmo tempo');
  assert.throws(() => G.ganho({ segManual: 0 }), RangeError);
  assert.throws(() => G.ganho({ notasMes: -1 }), RangeError);
  assert.throws(() => G.ganho({}, { pre: 0.5 }), RangeError);
  perto(G.MEDIDO.pre + G.MEDIDO.opcoes + G.MEDIDO.sem, 1, 1e-9, 'percentuais somam 1');
  const m = JSON.parse(fs.readFileSync(path.join(raiz, 'modulos', 'nota_fiscal', 'resultados', 'metricas.json'), 'utf8')).sugestoes_exibidas;
  perto(G.MEDIDO.pre, m.cobertura, 1e-9, 'medido pre = metricas.json'); perto(G.MEDIDO.opcoes, m.ambigua_mostra_opcoes, 1e-9, 'medido opcoes');
  perto(G.MEDIDO.sem, m.sem_sugestao, 1e-9, 'medido sem'); perto(G.MEDIDO.precisao, m.precisao, 1e-9, 'medido precisao');
  console.log('Ganho de tempo: modelo confere com calculo independente e com metricas.json');
}
