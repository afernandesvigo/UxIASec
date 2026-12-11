// Pantalla del marcador: TOP 10 a toda altura + popups EN SECUENCIA (3 s cada uno, ninguno se pierde).
// Todo lo que viene del servidor (alias, reto) se pinta con textContent: nunca es HTML.
(function () {
  const lista = document.getElementById("ranking"), vacio = document.getElementById("vacio");
  const capa = document.getElementById("popups"), pausa = document.getElementById("pausa");
  const conexion = document.getElementById("conexion"), aviso = document.getElementById("cola");
  const qr = document.getElementById("qr");
  const DURACION = 3000;
  const filas = new Map();
  let puntosPrevios = new Map();
  let ultimoTop = [];
  const num = n => Number(n || 0).toLocaleString(window.LOCALE);
  if (qr) qr.addEventListener("error", () => { qr.hidden = true; });   // sin QR, queda la URL

  function el(tag, cls, txt) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (txt !== undefined && txt !== null) e.textContent = txt;
    return e;
  }

  function paso() {   // altura de fila + hueco, a partir de las variables CSS
    const tmp = el("div");
    tmp.style.position = "absolute";
    tmp.style.visibility = "hidden";
    tmp.style.height = "calc(var(--alto) + var(--hueco))";
    document.body.appendChild(tmp); const h = tmp.getBoundingClientRect().height; tmp.remove();
    return h || window.innerHeight * 0.085;
  }

  function pintarRanking(top) {
    if (!Array.isArray(top)) return;
    ultimoTop = top;
    vacio.hidden = top.length > 0;
    const h = paso();
    const vistos = new Set();
    top.forEach((r, i) => {
      vistos.add(r.alias);
      let li = filas.get(r.alias);
      if (!li) {
        li = el("li", "fila entra");
        li.appendChild(el("span", "pos"));
        li.appendChild(el("span", "nombre", r.alias));
        li.appendChild(el("span", "pts"));
        li.style.top = (i * h) + "px";
        lista.appendChild(li);
        filas.set(r.alias, li);
        requestAnimationFrame(() => requestAnimationFrame(() => li.classList.remove("entra")));
      }
      li.querySelector(".pos").textContent = (i + 1) + ".";
      li.querySelector(".pts").textContent = num(r.puntos);
      li.classList.remove("p1", "p2", "p3");
      if (i < 3) li.classList.add("p" + (i + 1));
      const antes = puntosPrevios.get(r.alias);
      if (antes !== undefined && r.puntos > antes) { li.classList.add("sube"); setTimeout(() => li.classList.remove("sube"), 1400); }
      li.style.top = (i * h) + "px";
    });
    for (const [alias, li] of filas) {
      if (!vistos.has(alias)) { li.classList.add("sale"); filas.delete(alias); setTimeout(() => li.remove(), 700); }
    }
    puntosPrevios = new Map(top.map(r => [r.alias, r.puntos]));
  }

  // ── Cola de popups: temporizador fijo, no depende de eventos de animación ──
  const cola = [], vistosIds = new Set();
  let activo = null;
  function encolar(e) {
    if (vistosIds.has(e.id)) return;           // nunca dos veces el mismo
    vistosIds.add(e.id);
    cola.push(e);
    actualizarAviso();
    if (!activo) mostrarSiguiente();
  }
  function actualizarAviso() {
    aviso.hidden = cola.length === 0;
    aviso.textContent = "+" + cola.length + tr(" en cola");
  }
  function mostrarSiguiente() {
    const e = cola.shift();
    actualizarAviso();
    if (!e) { activo = null; return; }
    const d = el("div", "popup" + (e.primera ? " primera" : ""));
    d.appendChild(el("div", "quien", e.alias));
    d.appendChild(el("div", "que", tr("ha superado ") + e.reto));
    d.appendChild(el("div", "cuanto", "+" + num(e.puntos)));
    if (e.primera) d.appendChild(el("div", "sangre", tr("🩸 ¡Primera sangre!")));
    capa.appendChild(d);
    activo = d;
    window.lmPopups = (window.lmPopups || []).concat([{ id: e.id, alias: e.alias, reto: e.reto, t: Date.now() }]);
    setTimeout(() => { d.remove(); mostrarSiguiente(); }, DURACION);
  }

  function conectar() {
    const es = new EventSource("/pantalla/stream");
    es.addEventListener("ranking", m => pintarRanking(JSON.parse(m.data)));
    es.addEventListener("reto", m => encolar(JSON.parse(m.data)));
    es.addEventListener("pausa", m => { pausa.hidden = !JSON.parse(m.data).pausada; });
    es.onopen = () => { conexion.hidden = true; };
    es.onerror = () => { conexion.hidden = false; };
  }
  fetch("/pantalla/estado").then(r => r.json()).then(d => { pintarRanking(d.ranking); pausa.hidden = !d.pausada; })
    .catch(() => { conexion.hidden = false; });
  conectar();
  window.addEventListener("resize", () => pintarRanking(ultimoTop));   // mismo orden, nuevas alturas
})();
