/* Interface do infografico de ganho de tempo: le os controles, chama GanhoModelo e atualiza barras e cartoes. */
(function () {
  'use strict';
  const M = window.GanhoModelo, $ = id => document.getElementById(id);
  const campos = ['notasMes', 'itensNota', 'segManual', 'segConfirmar', 'segOpcoes'];
  const fmt = (n, d) => n.toLocaleString('pt-BR', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 });
  const dur = s => s >= 60 ? fmt(Math.floor(s / 60)) + ' min ' + fmt(Math.round(s % 60)) + ' s' : fmt(Math.round(s)) + ' s';

  function ler() {
    const p = {};
    for (const k of campos) p[k] = parseFloat($(k).value.replace(',', '.'));
    return p;
  }

  function atualizar() {
    const erro = $('erro'); erro.textContent = '';
    let r;
    try { r = M.ganho(ler()); } catch (e) { erro.textContent = 'Confira os valores: ' + e.message + '.'; return; }
    const p = ler();
    $('res-reducao').textContent = fmt(r.reducao * 100) + '%';
    $('res-horas').textContent = fmt(r.horasEconomizadas, 1) + ' h';
    $('res-horas-det').textContent = 'por mês (' + fmt(r.horasMesManual, 1) + ' h → ' + fmt(r.horasMesIA, 1) + ' h)';
    $('res-nota').textContent = dur(r.segNotaIA);
    $('res-nota-det').textContent = 'por nota, contra ' + dur(r.segNotaManual) + ' no manual';
    const max = r.segNotaManual || 1;
    $('barra-manual').style.width = '100%';
    $('barra-manual-txt').textContent = dur(r.segNotaManual);
    const partes = [['pre', 'Confirmar o que veio preenchido', 'c-pre'], ['opcoes', 'Escolher entre opções', 'c-opc'], ['sem', 'Preencher o que não teve sugestão', 'c-sem']];
    let html = '';
    for (const [k, rot, cor] of partes) {
      const seg = r.parcelas[k] * p.itensNota, larg = seg / max * 100;
      html += '<span class="seg ' + cor + '" style="width:' + larg.toFixed(2) + '%" title="' + rot + ': ' + dur(seg) + '"></span>';
    }
    $('barra-ia').innerHTML = html;
    $('barra-ia-txt').textContent = dur(r.segNotaIA);
    $('det-partes').innerHTML = partes.map(([k, rot, cor]) => '<li><i class="' + cor + '"></i>' + rot + ': <strong>' + dur(r.parcelas[k] * p.itensNota) + '</strong> por nota</li>').join('');
  }

  for (const k of campos) $(k).addEventListener('input', atualizar);
  $('restaurar').addEventListener('click', () => {
    for (const k of campos) $(k).value = String(+M.PADRAO[k].toFixed(1));
    atualizar();
  });
  const med = M.MEDIDO;
  for (const [id, v] of [['m-pre', med.pre], ['m-opcoes', med.opcoes], ['m-sem', med.sem]]) $(id).textContent = fmt(v * 100, 1) + '%';
  $('m-precisao').textContent = fmt(med.precisao * 100, 1) + '%';
  $('restaurar').click();
})();
