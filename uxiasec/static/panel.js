// Panel: alarmas nuevas, traza global en directo (todos los alumnos) y reinicio del marcador.
(function () {
  // «Reiniciar puntos» pide escribir la palabra: el servidor solo borra si llega REINICIAR.
  document.querySelectorAll("form.confirmar-reinicio").forEach(f => f.addEventListener("submit", e => {
    const palabra = tr("REINICIAR");
    const t = prompt(tr("Esto borra TODOS los puntos y el ranking. Escribe REINICIAR para confirmar:"));
    if ((t || "").trim().toUpperCase() !== palabra) { e.preventDefault(); return; }
    f.elements.confirmar.value = "REINICIAR";
  }));
  const contador = document.getElementById("contador-alarmas");
  let ultima = parseInt(contador.dataset.ultima || "0", 10), nuevas = 0;
  const tituloOriginal = document.title;
  const caja = document.getElementById("traza-global");
  const filtro = document.getElementById("filtro-lab"), soloExitos = document.getElementById("solo-exitos");
  let ultimaTraza = 0;
  const ICONOS = { entrada: "🧑", contexto: "📄", llm: "🧠", herramienta: "🔧", efecto: "📬",
    defensa: "🛡️", alarma: "🚨", exito: "🏁", respuesta: "💬", confirmacion: "✅", tarea: "⏱️" };
  function el(tag, cls, txt) { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }

  function pintar(t) {
    const b = el("div", "traza-bloque");
    b.dataset.lab = t.lab;
    b.dataset.relevante = (t.exitos && t.exitos.length) || (t.alarmas && t.alarmas.length) ? "1" : "0";
    b.appendChild(el("div", "traza-titulo", t.ts + " · " + t.lab + " · " + t.ip + tr(" · alumno ") + (t.autor || "") +
      (t.seguro ? tr(" · SEGURO") : tr(" · vulnerable")) + (t.exitos && t.exitos.length ? " · 🏁 " + t.exitos.map(tr).join(", ") : "") +
      (t.alarmas && t.alarmas.length ? " · 🚨 " + t.alarmas.map(tr).join(", ") : "")));
    (t.pasos || []).forEach(p => {
      if (p.tipo === "llm") return;
      const f = el("div", "paso paso-" + p.tipo);
      let txt = (ICONOS[p.tipo] || "•") + " ";
      if (p.tipo === "entrada" || p.tipo === "respuesta") txt += p.texto;
      else if (p.tipo === "herramienta") txt += (p.agente ? p.agente + " → " : "") + p.nombre + "(" + JSON.stringify(p.argumentos) + ") ↩ " + (p.resultado || "").slice(0, 600);
      else if (p.tipo === "efecto") txt += tr(p.efecto) + " [" + tr(p.estado) + "] " + JSON.stringify(trClaves(p.datos));
      else if (p.tipo === "alarma") txt += tr(p.alarma) + " " + (p.detalle || "");
      else txt += (p.tipo === "exito" ? tr(p.detalle) : p.detalle) || tr(p.decision) || JSON.stringify(p);
      f.appendChild(el("pre", "", txt));
      b.appendChild(f);
    });
    aplicarFiltro(b);
    caja.prepend(b);
    while (caja.children.length > 80) caja.lastChild.remove();
  }
  function aplicarFiltro(b) {
    const okLab = !filtro.value || b.dataset.lab === filtro.value;
    const okEx = !soloExitos.checked || b.dataset.relevante === "1";
    b.hidden = !(okLab && okEx);
  }
  filtro.addEventListener("change", () => [...caja.children].forEach(aplicarFiltro));
  soloExitos.addEventListener("change", () => [...caja.children].forEach(aplicarFiltro));

  async function sondear() {
    try {
      const r = await fetch("/panel/api/alarmas?desde=" + ultima);
      if (r.ok) {
        const lista = await r.json();
        if (lista.length) {
          nuevas += lista.length; ultima = lista[lista.length - 1].id;
          contador.textContent = nuevas + tr(" nueva(s): recarga para verlas");
          document.title = "🚨 (" + nuevas + ") " + tituloOriginal;
        }
      }
      const t = await fetch("/panel/api/trazas?desde=" + ultimaTraza);
      if (t.ok) {
        const lista = await t.json();
        lista.forEach(x => { pintar(x); ultimaTraza = Math.max(ultimaTraza, x.id); });
      }
      const g = await fetch("/panel/api/resumen");
      if (g.ok) { const d = await g.json(); document.getElementById("gasto").textContent = "$" + d.gasto.toFixed(4); }
    } catch (e) { /* reintenta */ }
  }
  sondear();
  setInterval(sondear, 4000);
})();
