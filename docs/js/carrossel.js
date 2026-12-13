/* Carrossel com navegacao manual (setas, abas, deslize). Sem rotacao automatica.
   Marcacao: [data-carrossel] > .trilho + botoes [data-ant] [data-prox] [data-ir="n"], contador [data-conta]
   e, opcional, link [data-fim] que substitui o botao "proximo" no ultimo item. */
(function () {
  'use strict';
  var reduz = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  Array.prototype.forEach.call(document.querySelectorAll('[data-carrossel]'), function (raiz) {
    var trilho = raiz.querySelector('.trilho');
    var itens = Array.prototype.slice.call(trilho.children);
    var ant = raiz.querySelector('[data-ant]'), prox = raiz.querySelector('[data-prox]');
    var fim = raiz.querySelector('[data-fim]'), conta = raiz.querySelector('[data-conta]');
    var abas = Array.prototype.slice.call(raiz.querySelectorAll('[data-ir]'));
    var atual = 0, espera;

    function posicao(i) { return itens[i].offsetLeft - itens[0].offsetLeft; }
    function visivel() {
      var melhor = 0, dist = Infinity;
      itens.forEach(function (c, i) { var d = Math.abs(posicao(i) - trilho.scrollLeft); if (d < dist) { dist = d; melhor = i; } });
      return melhor;
    }
    function pintar(i) {
      atual = i;
      var max = trilho.scrollWidth - trilho.clientWidth;
      var noFim = i === itens.length - 1 || (max > 0 && posicao(i) >= max - 2);
      if (conta) conta.textContent = (i + 1) + ' de ' + itens.length;
      if (ant) ant.disabled = i === 0;
      if (prox) { prox.disabled = noFim; if (fim) { prox.hidden = noFim; fim.hidden = !noFim; } }
      var ativa = null;
      abas.forEach(function (b) { if (+b.getAttribute('data-ir') <= i) ativa = b; });
      abas.forEach(function (b) { b.setAttribute('aria-current', b === ativa ? 'true' : 'false'); });
      if (raiz.hasAttribute('data-altura')) trilho.style.height = itens[i].offsetHeight + 'px';
    }
    function ir(i) {
      i = Math.max(0, Math.min(itens.length - 1, i));
      trilho.scrollTo({ left: posicao(i), behavior: reduz ? 'auto' : 'smooth' });
      pintar(i);
    }

    trilho.addEventListener('scroll', function () {
      clearTimeout(espera);
      espera = setTimeout(function () { if (Math.abs(posicao(atual) - trilho.scrollLeft) > 4) pintar(visivel()); }, 90);
    }, { passive: true });
    if (ant) ant.addEventListener('click', function () { ir(atual - 1); });
    if (prox) prox.addEventListener('click', function () { ir(atual + 1); });
    abas.forEach(function (b) { b.addEventListener('click', function () { ir(+b.getAttribute('data-ir')); }); });
    window.addEventListener('resize', function () { trilho.scrollLeft = posicao(atual); pintar(atual); });
    window.addEventListener('load', function () { pintar(atual); });
    Array.prototype.forEach.call(trilho.querySelectorAll('img'), function (img) { img.addEventListener('load', function () { pintar(atual); }); });
    pintar(0);
  });
})();
