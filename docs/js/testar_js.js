/* Confere o simulador em JavaScript contra os resultados do Python.
 * Uso: node docs/js/testar_js.js   (rode exportar_interativo.py antes) */
const fs = require('fs'), path = require('path'), assert = require('assert');
const M = require('./fluxo_modelo.js');
const raiz = path.resolve(__dirname, '..', '..');
const dados = JSON.parse(fs.readFileSync(path.join(raiz, 'docs', 'dados', 'fluxo_interativo.json'), 'utf8'));
const casos = JSON.parse(fs.readFileSync(path.join(raiz, 'modulos', 'fluxo_caixa', 'resultados', 'verificacao_simulador.json'), 'utf8'));
const perto = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, msg + ': js=' + a + ' python=' + b);
let n = 0;
for (const c of casos) {
  const base = dados.cortes.find(x => x.corte === c.corte).base100;
  const r = M.simularCompra(base, c.valor, c.parcelas, c.juros_mes), id = c.corte + ' ' + c.valor + ' ' + c.parcelas + 'x';
  perto(r.parcela, c.parcela, 0.01, id + ' parcela'); perto(r.custoExtra, c.custo_extra_juros, 0.02, id + ' custo extra'); perto(r.colchao, c.colchao, 0.001, id + ' colchao');
  for (const [lado, js] of [['a_vista', r.resumoAVista], ['parcelado', r.resumoParcelado]]) {
    perto(js.menor_saldo, c[lado].menor_saldo, 0.02, id + ' ' + lado + ' menor saldo');
    assert.strictEqual(js.dias_abaixo_colchao, c[lado].dias_abaixo_colchao, id + ' ' + lado + ' dias abaixo do colchao');
    assert.strictEqual(js.dias_negativos, c[lado].dias_negativos, id + ' ' + lado + ' dias negativos');
  }
  assert.strictEqual(r.veredito, c.veredito, id + ' veredito'); n++;
}
assert.throws(() => M.simularCompra([1, 2, 3], -5, 3, 0.02), RangeError);
assert.throws(() => M.simularCompra([1, 2, 3], 100, 0, 0.02), RangeError);
assert.throws(() => M.simularCompra([1, 2, 3], 100, 3, -0.01), RangeError);
assert.strictEqual(M.situacao([5, 3], [5, -1]), 'amarelo'); assert.strictEqual(M.situacao([-1], [-2]), 'vermelho'); assert.strictEqual(M.situacao([1], [1]), 'verde');
console.log('JS = Python em ' + n + ' casos; validacoes de entrada ok');
