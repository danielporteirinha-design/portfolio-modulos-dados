/* Interface da pagina interativa: filtros da projecao e simulador de compra. Depende de FluxoModelo. */
(function () {
  'use strict';
  const M = window.FluxoModelo;
  const COR = { historico: '#64748B', cauteloso: '#EF6C33', provavel: '#2563EB', otimista: '#1E7E34', realizado: '#334155', avista: '#C0392B', parcelado: '#4F7C82', sem: '#64748B' };
  const brl = v => (v < 0 ? '−' : '') + 'R$ ' + Math.abs(v).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const brl0 = v => (v < 0 ? '−' : '') + 'R$ ' + Math.abs(Math.round(v)).toLocaleString('pt-BR');
  const mil = v => (Math.abs(v) >= 1000 ? Math.round(v / 1000) + ' mil' : String(Math.round(v)));
  const $ = id => document.getElementById(id);
  let dados = null;

  function dataMais(iso, dias) { const d = new Date(iso + 'T12:00:00'); d.setDate(d.getDate() + dias); return d; }
  const fmt = d => d.toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' });
  const fmtL = d => d.toLocaleDateString('pt-BR', { weekday: 'short', day: '2-digit', month: '2-digit', year: 'numeric' });

  /* ---------- grafico SVG simples (sem biblioteca) ---------- */
  function desenhar(svg, series, opcoes) {
    const W = 640, H = 300, m = { e: 48, d: 12, t: 12, b: 28 };
    const todos = series.flatMap(s => s.y).concat(opcoes.linhas ? opcoes.linhas.map(l => l.y) : []);
    let lo = Math.min.apply(null, todos), hi = Math.max.apply(null, todos);
    if (lo > 0) lo = Math.min(0, lo); const pad = (hi - lo) * 0.08 || 1; lo -= lo < 0 ? pad : 0; hi += pad;
    const n = Math.max.apply(null, series.map(s => s.x0 + s.y.length));
    const X = i => m.e + (W - m.e - m.d) * i / Math.max(1, n - 1), Y = v => H - m.b - (H - m.t - m.b) * (v - lo) / (hi - lo);
    let h = '';
    const passo = Math.pow(10, Math.floor(Math.log10((hi - lo) / 4))); let p = passo; while ((hi - lo) / p > 6) p *= 2;
    for (let v = Math.ceil(lo / p) * p; v <= hi; v += p) h += '<line x1="' + m.e + '" x2="' + (W - m.d) + '" y1="' + Y(v) + '" y2="' + Y(v) + '" stroke="#E7EBF0"/><text x="' + (m.e - 6) + '" y="' + (Y(v) + 4) + '" text-anchor="end">' + mil(v) + '</text>';
    if (lo < 0) h += '<line x1="' + m.e + '" x2="' + (W - m.d) + '" y1="' + Y(0) + '" y2="' + Y(0) + '" stroke="#C0392B" stroke-dasharray="4 3"/>';
    (opcoes.linhas || []).forEach(l => { h += '<line x1="' + m.e + '" x2="' + (W - m.d) + '" y1="' + Y(l.y) + '" y2="' + Y(l.y) + '" stroke="' + l.cor + '" stroke-dasharray="2 4"/>'; });
    if (opcoes.marca != null) h += '<line x1="' + X(opcoes.marca) + '" x2="' + X(opcoes.marca) + '" y1="' + m.t + '" y2="' + (H - m.b) + '" stroke="#9aa5b1" stroke-dasharray="3 3"/><text x="' + (X(opcoes.marca) + 4) + '" y="' + (m.t + 10) + '">corte</text>';
    series.forEach(s => {
      const d = s.y.map((v, i) => (i ? 'L' : 'M') + X(s.x0 + i).toFixed(1) + ' ' + Y(v).toFixed(1)).join(' ');
      h += '<path d="' + d + '" fill="none" stroke="' + s.cor + '" stroke-width="' + (s.larg || 2.2) + '"' + (s.tracejado ? ' stroke-dasharray="6 4"' : '') + ' stroke-linejoin="round"/>';
    });
    (opcoes.rotulos || []).forEach(r => { h += '<text x="' + X(r.i) + '" y="' + (H - 8) + '" text-anchor="middle">' + r.t + '</text>'; });
    h += '<line id="mira-' + svg.id + '" y1="' + m.t + '" y2="' + (H - m.b) + '" stroke="#1F2937" stroke-opacity=".35" visibility="hidden"/>';
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H); svg.innerHTML = h;
    svg.onpointermove = svg.onpointerdown = ev => {
      const r = svg.getBoundingClientRect(), x = (ev.clientX - r.left) / r.width * W;
      const i = Math.max(0, Math.min(n - 1, Math.round((x - m.e) / (W - m.e - m.d) * (n - 1))));
      const mira = svg.querySelector('#mira-' + svg.id); mira.setAttribute('x1', X(i)); mira.setAttribute('x2', X(i)); mira.setAttribute('visibility', 'visible');
      opcoes.aoMover && opcoes.aoMover(i);
    };
    svg.onpointerleave = () => { const mi = svg.querySelector('#mira-' + svg.id); mi && mi.setAttribute('visibility', 'hidden'); };
  }

  /* ---------- projecao ---------- */
  function estado() {
    return {
      i: +$('semana').value, dias: +$('horizonte').value,
      cenarios: ['cauteloso', 'provavel', 'otimista'].filter(c => $('c-' + c).checked), realizado: $('comparar').checked,
    };
  }

  function atualizarProjecao() {
    const e = estado(), c = dados.cortes[e.i], N = e.dias;
    $('semana-rotulo').textContent = fmtL(new Date(c.corte + 'T12:00:00'));
    const prov = c.base100.slice(0, N), caut = c.cauteloso28.slice(0, N), otim = c.otimista28.slice(0, N), real = c.realizado28.slice(0, N);
    const series = [{ y: c.historico, x0: 0, cor: COR.historico, larg: 1.8 }];
    const off = c.historico.length - 1;   // o ponto de corte e' o ultimo do historico; a projecao comeca no dia seguinte
    const mapa = { cauteloso: [caut, COR.cauteloso], provavel: [prov, COR.provavel], otimista: [otim, COR.otimista] };
    e.cenarios.forEach(k => series.push({ y: [c.historico[off]].concat(mapa[k][0]), x0: off, cor: mapa[k][1], larg: k === 'provavel' ? 3 : 2 }));
    if (e.realizado) series.push({ y: [c.historico[off]].concat(real), x0: off, cor: COR.realizado, larg: 2, tracejado: true });
    const rot = []; for (let k = 0; k <= off + N; k += 7) rot.push({ i: k, t: fmt(dataMais(c.corte, k - off)) });
    desenhar($('grafico-proj'), series, {
      marca: off, rotulos: rot,
      aoMover: i => {
        const d = i - off; let t = fmt(dataMais(c.corte, d));
        if (i < off) t += ' · realizado ' + brl0(c.historico[i]);
        else if (i === off) t += ' · saldo no corte ' + brl0(c.historico[off]);
        else { e.cenarios.forEach(k => { t += ' · ' + k + ' ' + brl0(mapa[k][0][d - 1]); }); if (e.realizado) t += ' · realizado ' + brl0(real[d - 1]); }
        $('dica-proj').textContent = t;
      },
    });
    const cartoes = e.cenarios.map(k => {
      const s = mapa[k][0], r = M.resumo(s, 0);
      return '<div class="cartao"><small>Menor saldo · ' + k + '</small><strong class="' + (r.menor_saldo < 0 ? 'neg' : '') + '">' + brl0(r.menor_saldo) + '</strong><span>em ' + fmt(dataMais(c.corte, r.dia_menor + 1)) + ' · fim: ' + brl0(s[s.length - 1]) + '</span></div>';
    });
    if (e.realizado) {
      const er = prov[N - 1] - real[N - 1];
      cartoes.push('<div class="cartao"><small>Erro do provável no fim</small><strong>' + brl0(Math.abs(er)) + '</strong><span>' + (er > 0 ? 'projetou a mais' : 'projetou a menos') + ' · ' + (Math.abs(er) / Math.abs(real[N - 1]) * 100).toFixed(1).replace('.', ',') + '% do saldo</span></div>');
    }
    $('cartoes-proj').innerHTML = cartoes.join('');
    const sit = M.situacao(prov, caut), txt = { verde: 'Verde: o saldo não fica negativo, nem no cenário cauteloso', amarelo: 'Amarelo: só o cenário cauteloso fica negativo', vermelho: 'Vermelho: o saldo provável fica negativo' }[sit];
    $('situacao').className = 'selo ' + sit; $('situacao').textContent = txt;
    $('dica-proj').textContent = 'Toque ou passe o mouse sobre o gráfico para ver os valores do dia.';
    $('legenda-proj').innerHTML = '<span><i style="background:' + COR.historico + '"></i>realizado até o corte</span>' + e.cenarios.map(k => '<span><i style="background:' + mapa[k][1] + '"></i>' + k + '</span>').join('') + (e.realizado ? '<span><i style="background:' + COR.realizado + '"></i>realizado depois do corte</span>' : '');
    atualizarSimulador();
  }

  /* ---------- simulador ---------- */
  function atualizarSimulador() {
    const erro = $('erro-sim'); erro.textContent = '';
    const valor = parseFloat($('valor').value.replace(',', '.')), parcelas = +$('parcelas').value, juros = parseFloat($('juros').value.replace(',', '.')) / 100;
    if (!(valor > 0)) { erro.textContent = 'Informe um valor maior que zero.'; return; }
    if (!(juros >= 0) || juros > 0.2) { erro.textContent = 'Informe juros entre 0% e 20% ao mês.'; return; }
    const c = dados.cortes[+$('semana').value];
    let r; try { r = M.simularCompra(c.base100, valor, parcelas, juros); } catch (x) { erro.textContent = x.message; return; }
    const cartao = (t, rs, extra) => '<div class="cartao"><small>' + t + '</small><strong class="' + (rs.menor_saldo < 0 ? 'neg' : 'pos') + '">' + brl0(rs.menor_saldo) + '</strong><span>menor saldo em ' + fmt(dataMais(c.corte, rs.dia_menor + 1)) + '</span><span>' + rs.dias_negativos + ' dias no vermelho · ' + rs.dias_abaixo_colchao + ' abaixo da reserva</span>' + extra + '</div>';
    $('cartoes-sim').innerHTML = cartao('À vista (' + brl0(valor) + ')', r.resumoAVista, '') + cartao('Parcelado ' + parcelas + 'x de ' + brl(r.parcela), r.resumoParcelado, '<span>custo dos juros: ' + brl(r.custoExtra) + '</span>');
    const v = $('veredito'); v.textContent = r.veredito; v.className = 'veredito' + (r.veredito.startsWith('As duas') ? ' alerta' : '');
    const colchaoLinha = [{ y: r.colchao, cor: '#EF9F27' }];
    desenhar($('grafico-sim'), [
      { y: c.base100, x0: 0, cor: COR.sem, larg: 1.8 }, { y: r.aVista, x0: 0, cor: COR.avista, larg: 2.4 }, { y: r.parcelado, x0: 0, cor: COR.parcelado, larg: 2.4 }],
      { linhas: colchaoLinha, rotulos: [0, 20, 40, 60, 80, 99].map(k => ({ i: k, t: fmt(dataMais(c.corte, k + 1)) })),
        aoMover: i => { $('dica-sim').textContent = fmt(dataMais(c.corte, i + 1)) + ' · sem compra ' + brl0(c.base100[i]) + ' · à vista ' + brl0(r.aVista[i]) + ' · parcelado ' + brl0(r.parcelado[i]); } });
    $('dica-sim').textContent = 'Linha pontilhada laranja: reserva mínima de segurança (' + brl0(r.colchao) + ').';
  }

  /* ---------- inicio ---------- */
  fetch('dados/fluxo_interativo.json').then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }).then(d => {
    dados = d; const s = $('semana'); s.max = d.cortes.length - 1; s.value = Math.min(d.cortes.length - 1, 30);
    ['semana', 'horizonte', 'c-cauteloso', 'c-provavel', 'c-otimista', 'comparar'].forEach(id => $(id).addEventListener('input', atualizarProjecao));
    ['valor', 'parcelas', 'juros'].forEach(id => $(id).addEventListener('input', atualizarSimulador));
    $('carregando').hidden = true; $('app').hidden = false; atualizarProjecao();
  }).catch(err => { $('carregando').textContent = 'Não foi possível carregar os dados (' + err.message + '). Abra a página por um servidor web ou pelo GitHub Pages.'; });
})();
