/* Carrossel de trabalhos: rotacao automatica a cada 4 s, pausa ao tocar/passar o mouse/focar, respeita prefers-reduced-motion. */
(function () {
  'use strict';
  var trilho = document.getElementById('trilho');
  if (!trilho) return;
  var cartoes = Array.prototype.slice.call(trilho.children);
  var pontos = document.getElementById('pontos');
  var btnPausa = document.getElementById('pausa');
  var atual = 0, timer = null, pausadoPeloUsuario = false;
  var reduz = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  cartoes.forEach(function (c, i) {
    var b = document.createElement('button');
    b.type = 'button'; b.setAttribute('aria-label', 'Ir ao trabalho ' + (i + 1));
    b.addEventListener('click', function () { ir(i); parar(); });
    pontos.appendChild(b);
  });

  function marcar() {
    Array.prototype.forEach.call(pontos.children, function (b, i) { b.setAttribute('aria-current', i === atual ? 'true' : 'false'); });
  }
  function ir(i) {
    atual = (i + cartoes.length) % cartoes.length;
    var c = cartoes[atual];
    trilho.scrollTo({ left: c.offsetLeft - (trilho.clientWidth - c.clientWidth) / 2, behavior: reduz ? 'auto' : 'smooth' });
    marcar();
  }
  function iniciar() { if (reduz || pausadoPeloUsuario || timer || (window.matchMedia && window.matchMedia('(min-width:640px)').matches)) return; timer = setInterval(function () { ir(atual + 1); }, 4000); }
  function parar() { if (timer) { clearInterval(timer); timer = null; } }

  trilho.addEventListener('scroll', function () {
    var centro = trilho.scrollLeft + trilho.clientWidth / 2, melhor = 0, dist = Infinity;
    cartoes.forEach(function (c, i) { var d = Math.abs(c.offsetLeft + c.clientWidth / 2 - centro); if (d < dist) { dist = d; melhor = i; } });
    if (melhor !== atual) { atual = melhor; marcar(); }
  }, { passive: true });
  ['pointerdown', 'touchstart', 'focusin', 'mouseenter'].forEach(function (ev) { trilho.addEventListener(ev, parar, { passive: true }); });
  ['mouseleave', 'focusout'].forEach(function (ev) { trilho.addEventListener(ev, iniciar); });
  document.getElementById('ant').addEventListener('click', function () { ir(atual - 1); parar(); });
  document.getElementById('prox').addEventListener('click', function () { ir(atual + 1); parar(); });
  btnPausa.addEventListener('click', function () {
    pausadoPeloUsuario = !pausadoPeloUsuario;
    btnPausa.setAttribute('aria-pressed', String(pausadoPeloUsuario));
    btnPausa.textContent = pausadoPeloUsuario ? 'Retomar' : 'Pausar';
    pausadoPeloUsuario ? parar() : iniciar();
  });
  if (reduz) btnPausa.hidden = true;
  marcar(); iniciar();
})();
