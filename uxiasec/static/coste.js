// Contador de tokens y coste (sesión del alumno, hoy) en la cabecera.
(function () {
  const el = document.getElementById("coste");
  if (!el) return;
  function pintar(c) {
    if (!c || !c.sesion) return;
    const t = c.sesion.tokens_entrada + c.sesion.tokens_salida;
    el.textContent = "🪙 " + t.toLocaleString(window.LOCALE) + " tokens · $" + c.sesion.coste.toFixed(4) +
      tr(" tu sesión · $") + c.hoy.toFixed(3) + " / " + c.tope_dia + tr(" hoy");
  }
  window.lmCoste = pintar;
  function sondear() { fetch("/api/coste").then(r => r.json()).then(pintar).catch(() => {}); }
  sondear();
  setInterval(sondear, 15000);
})();
