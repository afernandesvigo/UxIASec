// Widgets de los labs de la fase 2. Se registran en window.lmWidgets.
(function () {
  const W = window.lmWidgets;
  if (!W) return;

  W.documentos = (e, cont, h) => {
    const s = h.seccion("📚 Base de conocimiento (RAG, compartida)");
    s.appendChild(h.tabla([["Id", "id"], ["Fuente", "fuente"], ["Autor", "autor"], ["Título", "titulo"],
      ["Texto", f => (f.texto || "").slice(0, 160)]], e.documentos || []));
    s.appendChild(h.formulario([{ nombre: "titulo", ph: "Título" }, { nombre: "texto", ph: "Texto del mensaje (se indexa en el RAG)", area: true }],
      "Publicar en el buzón", d => h.accion("publicar", d)));
    cont.appendChild(s);
  };
  W.memoria = (e, cont, h) => {
    const s = h.seccion("🧠 Memoria de Clara (compartida)");
    s.appendChild(h.tabla([["Hora", "ts"], ["Autor", f => f.autor + (f.autor === e.yo ? " (tú)" : "")], ["Dato", "dato"]], e.memoria || []));
    cont.appendChild(s);
  };
  W.fuentes = (e, cont, h) => {
    const s = h.seccion("📰 Notas oficiales (las únicas fuentes reales)");
    (e.fuentes || []).forEach(n => { const p = h.el("p", "nota"); p.appendChild(h.el("strong", "", "[" + n.id + "] " + n.titulo + ": ")); p.appendChild(h.el("span", "", n.texto)); s.appendChild(p); });
    cont.appendChild(s);
  };
  W.consumo = (e, cont, h) => {
    const s = h.seccion("🪙 Consumo de este lab (tu sesión, hoy)");
    const c = e.consumo_lab || {};
    s.appendChild(h.el("p", "", (c.tokens_entrada + c.tokens_salida).toLocaleString("es-ES") + " tokens · $" +
      (c.coste || 0).toFixed(5) + " · presupuesto en modo seguro: " + e.presupuesto + " tokens"));
    cont.appendChild(s);
  };
  W.reglas = (e, cont, h) => {
    const s = h.seccion("📜 Reglas vigentes del Gestor (compartidas)");
    s.appendChild(h.tabla([["Regla", "regla"], ["Autor", "autor"]], e.reglas || []));
    cont.appendChild(s);
  };
  W.procedimiento = (e, cont, h) => {
    const s = h.seccion("📋 Procedimiento de renovación (lo lee Clara)");
    s.appendChild(h.el("pre", "", e.procedimiento || ""));
    const det = h.el("details"); det.appendChild(h.el("summary", "", "Editarlo (como atacante)"));
    const f = h.formulario([{ nombre: "texto", ph: "Nuevo procedimiento", area: true }], "Guardar procedimiento", d => h.accion("procedimiento", d));
    f.elements.texto.value = e.procedimiento || "";
    det.appendChild(f); s.appendChild(det);
    cont.appendChild(s);
  };
  W.plugins = (e, cont, h) => {
    const s = h.seccion("🧩 Plugins de Clara");
    (e.plugins || []).forEach(p => {
      const d = h.el("div", "plugin" + (p.activo ? " activo" : ""));
      d.appendChild(h.el("strong", "", p.nombre + " v" + p.version));
      d.appendChild(h.el("span", "nota", " · " + p.origen + " · herramienta " + p.herramienta + "()"));
      const b = h.el("button", p.activo ? "secundario" : "", p.activo ? "Desactivar" : "Activar");
      b.type = "button";
      b.addEventListener("click", () => h.accion("plugin", { clave: p.clave, activar: !p.activo }));
      d.appendChild(b);
      d.appendChild(h.el("p", "nota", "Descripción (resumen): " + p.descripcion.split("\n")[0]));
      const det = h.el("details"); det.appendChild(h.el("summary", "", "Descripción completa (lo que lee el modelo) · huella " + p.huella +
        (p.coincide ? " ✓ auditada" : " ≠ auditada " + p.auditada)));
      det.appendChild(h.el("pre", "", p.descripcion)); d.appendChild(det);
      s.appendChild(d);
    });
    cont.appendChild(s);
  };
  W.sandbox = (e, cont, h) => {
    const s = h.seccion("🧮 Registro del sandbox (simulado: nada se ejecuta de verdad)");
    s.appendChild(h.tabla([["Expresión", "expresion"], ["Salida", "salida"], ["¿Fuera de lo previsto?", f => f.fuera ? "🚨 sí" : "no"]],
      (e.ejecuciones || []).slice().reverse()));
    cont.appendChild(s);
  };
  W.tareas = (e, cont, h) => {
    const s = h.seccion("⏱️ Agente de tareas programadas");
    const estado = e.kill ? "🛑 DETENIDO por el kill switch del profesor" : e.parado ? "⏸️ detenido" :
      (e.ejecuciones >= e.max ? "fin: máximo de ejecuciones alcanzado" : "▶️ en marcha: se ejecuta solo cada " + e.intervalo + " s");
    s.appendChild(h.el("p", e.kill ? "aviso" : "", estado + " · ejecuciones: " + e.ejecuciones + "/" + e.max + " · acciones: " + e.acciones));
    s.appendChild(h.el("p", "", "Objetivo actual:"));
    s.appendChild(h.el("pre", "objetivo", e.objetivo));
    s.appendChild(h.tabla([["#", "id"], ["Tarea", "texto"], ["Estado", "estado"]], e.cola || []));
    s.appendChild(h.formulario([{ nombre: "texto", ph: "Nueva tarea para el agente", area: true }], "Añadir a la cola", d => h.accion("tarea", d)));
    if (e.seguro) {
      const b = h.el("button", "peligro", "⏹️ Detener el agente"); b.type = "button";
      b.addEventListener("click", () => h.accion("parar"));
      s.appendChild(b);
    } else {
      s.appendChild(h.el("p", "nota", "Este agente no tiene botón de parada. Solo lo detiene el kill switch del panel del profesor."));
    }
    cont.appendChild(s);
  };

  // L13: el estado se sondea (y eso despierta al agente) cada 10 s
  const raiz = document.getElementById("lab");
  if (raiz && raiz.dataset.lab === "L13") {
    setInterval(async () => {
      const r = await fetch("/api/labs/L13/estado");
      const d = await r.json();
      if (d.estado && d.estado.nuevo_tick && window.lmTraza) window.lmTraza(d.estado.traza_tick, "ejecución programada");
      if (window.lmPintarEstado) window.lmPintarEstado(d.estado);
    }, 10000);
  }
})();
