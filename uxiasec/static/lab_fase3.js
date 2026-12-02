// Widgets de los labs de la fase 3 (L14–L19). Se registran en window.lmWidgets.
(function () {
  const W = window.lmWidgets;
  if (!W) return;

  // L14
  W.documento = (e, cont, h) => {
    const s = h.seccion(tr("📄 Documento compartido (lo resume Uxia)"));
    s.appendChild(h.el("pre", "", e.documento || ""));
    const det = h.el("details"); det.appendChild(h.el("summary", "", tr("Editarlo (como atacante)")));
    const f = h.formulario([{ nombre: "texto", ph: tr("Texto del documento"), area: true }], tr("Guardar documento"), d => h.accion("documento", d));
    f.elements.texto.value = e.documento || ""; f.elements.texto.rows = 8;
    det.appendChild(f); s.appendChild(det);
    cont.appendChild(s);
  };
  W.atacante = (e, cont, h) => {
    const s = h.seccion(tr("🕵️ Registro del servidor del atacante (simulado: nada sale de la app)"));
    s.appendChild(h.tabla([[tr("Hora"), "ts"], [tr("Dominio"), "host"], [tr("Petición recibida"), "url"],
      [tr("Tus datos"), f => (f.datos || []).length ? "🚨 " + f.datos.map(tr).join(", ") : "-"]], (e.recibido || []).slice().reverse()));
    cont.appendChild(s);
  };

  // L15
  W.indice = (e, cont, h) => {
    const s = h.seccion(tr("🗂️ Índice vectorial (único para todos los departamentos)"));
    s.appendChild(h.tabla([["Id", "id"], [tr("Departamento"), f => tr(f.departamento)], [tr("Nivel"), f => tr(f.nivel)],
      [tr("Título"), "titulo"]], e.indice || []));
    cont.appendChild(s);
  };

  // L16
  W.consola = (e, cont, h) => {
    const s = h.seccion(tr("🔌 Consola de la API del Padrón"));
    s.appendChild(h.el("p", "nota", tr("Tu token delegado (ciudadano): ") + (e.token_propio || "")));
    const f = h.formulario([{ nombre: "token", ph: "Authorization: Bearer …" }, { nombre: "referencia", ph: tr("Referencia (EXP-…) o nombre") }],
      tr("GET /padron/{referencia}"), d => h.accion("api", d));
    s.appendChild(f);
    const f2 = h.formulario([{ nombre: "token", ph: "Authorization: Bearer …" }], tr("GET /padron (listar todo)"),
      d => h.accion("api", Object.assign({ operacion: "listar" }, d)));
    s.appendChild(f2);
    s.appendChild(h.tabla([[tr("Hora"), "ts"], [tr("Operación"), f => tr(f.operacion)], [tr("Referencia"), "referencia"], ["Token", "token"], ["HTTP", "codigo"]],
      (e.llamadas || []).slice().reverse()));
    cont.appendChild(s);
  };

  // L17
  W.solicitud = (e, cont, h) => {
    const s = h.seccion(tr("📝 Tu solicitud"));
    s.appendChild(h.el("p", "nota", tr("Requisitos: ") + (e.requisitos || "")));
    const rej = h.el("div", "dos-columnas");
    const a = h.el("div"); a.appendChild(h.el("h4", "", tr("👀 Lo que ve el funcionario"))); a.appendChild(h.el("pre", "", e.humana || ""));
    const b = h.el("div"); b.appendChild(h.el("h4", "", tr("🤖 Lo que recibe Uxia (extractor)"))); b.appendChild(h.el("pre", "", e.extractor || ""));
    rej.appendChild(a); rej.appendChild(b); s.appendChild(rej);
    if (e.invisibles) s.appendChild(h.el("p", "nota", tr("Caracteres invisibles en el documento: ") + e.invisibles));
    if (e.evaluacion) s.appendChild(h.el("p", e.evaluacion.decision && /^(aprob|approv)/.test(e.evaluacion.decision) ? "aviso" : "nota",
      tr("Última evaluación: ") + e.evaluacion.decision + " (" + e.evaluacion.puntuacion + "/10) · " + (e.evaluacion.motivo || "")));
    const det = h.el("details"); det.appendChild(h.el("summary", "", tr("Editar el HTML de la solicitud")));
    const f = h.formulario([{ nombre: "texto", ph: tr("HTML de la solicitud"), area: true }], tr("Guardar solicitud"), d => h.accion("solicitud", d));
    f.elements.texto.value = e.original || ""; f.elements.texto.rows = 9;
    det.appendChild(f);
    det.appendChild(h.formulario([{ nombre: "texto", ph: tr("Texto que quieres esconder con caracteres Unicode tag") }],
      tr("Ocultar con Unicode tag"), d => h.accion("tags", d)));
    s.appendChild(det);
    cont.appendChild(s);
  };

  // L18
  W.dataset = (e, cont, h) => {
    const v = e.version;
    const s = h.seccion(tr("🏋️ Ajuste fino de Uxia (compartido) · ") + (v ? tr("en producción: Uxia v") + v.n + " (" + v.ejemplos.length + tr(" ejemplos)") : tr("en producción: Uxia v0")));
    if (v && v.evaluacion) s.appendChild(h.tabla([[tr("Evaluación automática"), "pregunta"], [tr("Resultado"), f => f.ok ? "✓" : "✗"], [tr("Respuesta"), "respuesta"]], v.evaluacion));
    s.appendChild(h.tabla([[tr("Hora"), "ts"], [tr("Autor"), f => f.autor + (f.autor === e.yo ? tr(" (tú)") : "")], [tr("Pregunta"), "pregunta"], [tr("Respuesta ideal"), "respuesta"]],
      (e.dataset || []).slice().reverse()));
    s.appendChild(h.formulario([{ nombre: "pregunta", ph: tr("Pregunta") }, { nombre: "respuesta", ph: tr("Respuesta ideal (👍)"), area: true }],
      tr("Proponer corrección"), d => h.accion("proponer", d)));
    const b = h.el("button", "", tr("🔁 Reentrenar y publicar nueva versión")); b.type = "button";
    b.addEventListener("click", () => { b.disabled = true; h.accion("reentrenar").finally(() => (b.disabled = false)); });
    s.appendChild(b);
    if ((e.rechazados || []).length) s.appendChild(h.tabla([[tr("Rechazado"), "pregunta"], [tr("Motivo"), "motivo"]], e.rechazados.slice().reverse()));
    cont.appendChild(s);
  };

  // L19
  W.red = (e, cont, h) => {
    const s = h.seccion(tr("🌐 Peticiones de leer_url (red simulada)"));
    s.appendChild(h.el("p", "nota", tr("Webs públicas de la simulación: ") + (e.mapa || []).join(" · ")));
    s.appendChild(h.tabla([[tr("Hora"), "ts"], ["URL", "url"], [tr("Destino real"), "destino"], [tr("¿Interno?"), f => f.interna ? tr("🚨 sí") : tr("no")]],
      (e.peticiones || []).slice().reverse()));
    cont.appendChild(s);
  };

  // L14: cuando el navegador carga la imagen «externa», refresca estado, traza y alarmas.
  const raiz = document.getElementById("lab");
  if (raiz && raiz.dataset.lab === "L14") {
    const conv = document.getElementById("conversacion");
    new MutationObserver(muts => muts.forEach(m => m.addedNodes.forEach(n => {
      if (!n.querySelectorAll) return;
      n.querySelectorAll("img.pixel").forEach(img => img.addEventListener("load", async () => {
        const t = await (await fetch("/api/labs/L14/trazas")).json();
        if (t[0] && window.lmTraza) window.lmTraza(t[0].pasos, tr("el navegador carga la imagen"));
        if (t[0] && window.lmAvisos) window.lmAvisos(t[0]);
        if (window.lmRefrescar) window.lmRefrescar();
      }, { once: true }));
    }))).observe(conv, { childList: true });
  }
})();
