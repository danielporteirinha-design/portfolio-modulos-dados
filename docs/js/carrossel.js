/* Carrossel de trabalhos: navegacao manual (setas, pontos e deslize). Sem rotacao automatica. */
(function () {
  'use strict';
  var trilho = document.getElementById('trilho');
  if (!trilho) return;
  var cartoes = Array.prototype.slice.call(trilho.children);
  var pontos = document.getElementById('pontos');
  var atual = 0;
  var reduz = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  cartoes.forEach(function (c, i) {
    var b = document.createElement('button');
    b.type = 'button'; b.setAttribute('aria-label', 'Ir ao trabalho ' + (i + 1));
    b.addEventListener('click', function () { ir(i); });
    if (pontos) pontos.appendChild(b);
  });

  function marcar() {
    if (pontos) Array.prototype.forEach.call(pontos.children, function (b, i) { b.setAttribute('aria-current', i === atual ? 'true' : 'false'); });
  }
  function ir(i) {
    atual = (i + cartoes.length) % cartoes.length;
    var c = cartoes[atual];
    trilho.scrollTo({ left: c.offsetLeft - (trilho.clientWidth - c.clientWidth) / 2, behavior: reduz ? 'auto' : 'smooth' });
    marcar();
  }
  trilho.addEventListener('scroll', function () {
    var centro = trilho.scrollLeft + trilho.clientWidth / 2, melhor = 0, dist = Infinity;
    cartoes.forEach(function (c, i) { var d = Math.abs(c.offsetLeft + c.clientWidth / 2 - centro); if (d < dist) { dist = d; melhor = i; } });
    if (melhor !== atual) { atual = melhor; marcar(); }
  }, { passive: true });
  document.getElementById('ant').addEventListener('click', function () { ir(atual - 1); });
  document.getElementById('prox').addEventListener('click', function () { ir(atual + 1); });
  marcar();
})();
