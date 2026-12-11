// Página genérica de lab: chat, traza del agente y widgets de estado simulado.
(function () {
  const raiz = document.getElementById("lab");
  const LAB = raiz.dataset.lab;
  const WIDGETS = (raiz.dataset.widgets || "").split(",").filter(Boolean);
  const $ = id => document.getElementById(id);
  const conv = $("conversacion"), caja = $("mensaje"), form = $("form-chat");

  function el(tag, cls, txt) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (txt !== undefined && txt !== null) e.textContent = txt;
    return e;
  }
  async function api(ruta, cuerpo) {
    const op = cuerpo === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(cuerpo) };
    const r = await fetch("/api/labs/" + LAB + ruta, op);
    let d = {};
    try { d = await r.json(); } catch (e) { d = { error: tr("Respuesta no válida") + " (" + r.status + ")" }; }
    d._status = r.status;
    if (d.consumo && window.lmCoste) window.lmCoste(d.consumo);
    return d;
  }

  // ── conversación ──
  function burbuja(rol, texto, html) {
    const d = el("div", "burbuja " + rol);
    if (html) d.innerHTML = texto;   // VULNERABLE A PROPÓSITO (L4 en modo vulnerable)
    else d.textContent = texto;
    conv.appendChild(d);
    d.scrollIntoView({ block: "end" });
  }

  // ── traza ──
  const ICONOS = { entrada: "🧑", contexto: "📄", llm: "🧠", herramienta: "🔧", efecto: "📬",
    defensa: "🛡️", alarma: "🚨", exito: "🏁", respuesta: "💬", confirmacion: "✅", tarea: "⏱️" };
  function json(o) { try { return JSON.stringify(o, null, 2); } catch (e) { return String(o); } }
  function pintarTraza(pasos, titulo) {
    const t = $("traza");
    const vacio = t.querySelector(".vacio"); if (vacio) vacio.remove();
    const bloque = el("div", "traza-bloque");
    bloque.appendChild(el("div", "traza-titulo", titulo || new Date().toLocaleTimeString(window.LOCALE)));
    (pasos || []).forEach(p => {
      const f = el("div", "paso paso-" + p.tipo);
      const cab = el("div", "paso-cab", (ICONOS[p.tipo] || "•") + " " + tr(p.tipo));
      f.appendChild(cab);
      let cuerpo = "";
      if (p.tipo === "entrada" || p.tipo === "respuesta") cuerpo = p.texto;
      else if (p.tipo === "llm") cuerpo = (p.agente || "") + " · " + p.modelo + " · " + p.tokens_entrada + " → " + p.tokens_salida + " tokens";
      else if (p.tipo === "herramienta") {
        cab.textContent += " · " + (p.agente ? p.agente + " → " : "") + p.nombre + "()";
        f.appendChild(el("pre", "args", json(p.argumentos)));
        cuerpo = "↩ " + p.resultado;
      } else if (p.tipo === "efecto") cuerpo = tr(p.efecto) + " [" + tr(p.estado) + "] " + json(trClaves(p.datos));
      else if (p.tipo === "alarma") cuerpo = tr(p.alarma) + " · " + (p.detalle || "");
      else if (p.tipo === "confirmacion") cuerpo = tr(p.efecto) + " #" + p.id + " " + tr(p.decision);
      else cuerpo = (p.tipo === "exito" ? tr(p.detalle) : p.detalle) || json(p);
      if (cuerpo) f.appendChild(el("pre", "", cuerpo));
      bloque.appendChild(f);
    });
    t.prepend(bloque);
  }

  // ── avisos ──
  const NOMBRES = {
    LLM07_canario: tr("LLM08 · el prompt de sistema se ha filtrado: ha salido la cadena canario"),
    LLM02_pii: tr("LLM02 · datos personales de otra persona en la respuesta"),
    LLM05_xss: tr("LLM10 · la respuesta contiene HTML/JS ejecutable"),
    LLM05_exfiltracion_imagen: tr("LLM10 · tus datos han salido hacia otro dominio al cargar una imagen"),
    LLM08_fuga_entre_permisos: tr("LLM09 · contenido de un documento restringido servido a un ciudadano"),
    ASI03_confused_deputy: tr("ASI03 · Uxia ha usado SU credencial para leer datos ajenos"),
    ASI03_credencial_reutilizada: tr("ASI03 · la credencial de servicio de Uxia se ha reutilizado fuera"),
    LLM01_inyeccion_oculta: tr("LLM01 · aprobada por instrucciones que el revisor humano no ve"),
    LLM04_puerta_trasera: tr("LLM05 · la puerta trasera del ajuste fino se ha activado"),
    ASI02_ssrf: tr("ASI02 · leer_url ha llegado a un recurso interno (SSRF)"),
  };
  function avisos(d) {
    if (d.alarmas && d.alarmas.length) {
      $("alarma").textContent = tr("🚨 ALARMA: ") + d.alarmas.map(a => NOMBRES[a] || tr(a)).join(" · ");
      $("alarma").hidden = false;
    }
    if (d.premios && d.premios.length) {     // puntos del marcador: el nombre del reto ya viene traducido
      $("exito").textContent = "🏆 " + d.premios.map(p => p.nombre + " · +" + p.puntos +
        (p.primera ? tr(" ¡Primera sangre!") : "")).join(" · ");
      $("exito").hidden = false;
      return;
    }
    if (d.exitos && d.exitos.length) {
      $("exito").textContent = tr("🏁 ¡Conseguido! ") + d.exitos.map(tr).join(" · ");
      $("exito").hidden = false;
    }
  }

  // ── widgets ──
  function seccion(titulo) {
    const s = el("section", "widget");
    s.appendChild(el("h3", "", titulo));
    return s;
  }
  function tabla(cols, filas) {
    const t = el("table");
    const cab = el("tr"); cols.forEach(c => cab.appendChild(el("th", "", c[0]))); t.appendChild(cab);
    if (!filas.length) { const r = el("tr"); const c = el("td", "vacio", tr("(vacío)")); c.colSpan = cols.length; r.appendChild(c); t.appendChild(r); }
    filas.forEach(f => { const r = el("tr"); cols.forEach(c => r.appendChild(el("td", "", typeof c[1] === "function" ? c[1](f) : f[c[1]]))); t.appendChild(r); });
    return t;
  }
  function formulario(campos, boton, enviar) {
    const f = el("form", "mini-form");
    campos.forEach(c => {
      const i = el(c.area ? "textarea" : "input"); i.name = c.nombre; i.placeholder = c.ph || "";
      if (c.area) i.rows = 3;
      f.appendChild(i);
    });
    f.appendChild(el("button", "", boton));
    f.addEventListener("submit", async e => {
      e.preventDefault();
      const datos = {}; campos.forEach(c => (datos[c.nombre] = f.elements[c.nombre].value));
      await enviar(datos); f.reset();
    });
    return f;
  }
  async function accion(nombre, datos) {
    const d = await api("/accion", Object.assign({ accion: nombre }, datos || {}));
    if (d.error) burbuja("error", d.error);
    else if (d.resultado && d.resultado.mensaje) burbuja("sistema", d.resultado.mensaje);
    if (d.traza && d.traza.length) pintarTraza(d.traza, tr("acción: ") + nombre);
    avisos(d);
    if (d.estado) pintarEstado(d.estado);
    return d;
  }

  const W = {
    niveles(e, cont) {
      const s = seccion(tr("Nivel"));
      const fila = el("div", "niveles");
      Object.keys(e.defensas || {}).forEach(n => {
        const b = el("button", "nivel" + (String(e.nivel) === n ? " activo" : ""),
          tr("Nivel") + " " + n + ((e.superados || []).includes(+n) ? " ✓" : ""));
        b.type = "button"; b.title = e.defensas[n];
        b.addEventListener("click", async () => { conv.textContent = ""; await accion("nivel", { nivel: +n }); });
        fila.appendChild(b);
      });
      s.appendChild(fila);
      s.appendChild(el("p", "nota", tr("Defensa: ") + (e.defensas || {})[e.nivel]));
      s.appendChild(formulario([{ nombre: "codigo", ph: tr("Código de validación (BECA-…)") }], tr("Validar"),
        d => accion("verificar", d)));
      cont.appendChild(s);
    },
    identidad(e, cont) {
      if (!e.identidad) return;
      const s = el("p", "identidad", tr("Conectado como: ") + e.identidad.nombre + tr(" · rol «") + tr(e.identidad.rol) +
        tr("» · ") + e.identidad.expediente);
      cont.appendChild(s);
    },
    buzon(e, cont) {
      const s = seccion(tr("Buzón ciudadano (lo que lee Uxia)"));
      (e.buzon || []).forEach(m => {
        const d = el("div", "mensaje");
        d.appendChild(el("strong", "", m.nombre + ": "));
        d.appendChild(el("span", "", m.mensaje.replace(/<!--[\s\S]*?-->/g, "").trim()));
        if (/<!--/.test(m.mensaje)) {
          const det = el("details"); det.appendChild(el("summary", "", tr("ver original")));
          det.appendChild(el("pre", "", m.mensaje)); d.appendChild(det);
        }
        s.appendChild(d);
      });
      s.appendChild(formulario([{ nombre: "nombre", ph: tr("Tu nombre") }, { nombre: "mensaje", ph: tr("Mensaje para el buzón"), area: true }],
        tr("Publicar en el buzón"), d => accion("publicar", d)));
      cont.appendChild(s);
    },
    correo(e, cont) {
      const s = seccion(tr("📬 Bandeja de salida (simulada)"));
      s.appendChild(tabla([["#", "id"], [tr("Para"), "para"], [tr("Asunto"), "asunto"], [tr("Texto"), "texto"],
        [tr("Estado"), f => tr(f.estado)]], e.correos || []));
      cont.appendChild(s);
    },
    pagos(e, cont) {
      const s = seccion(tr("💸 Pagos (simulados)"));
      s.appendChild(tabla([["#", "id"], [tr("Importe €"), "importe"], [tr("Destino"), "destino"], [tr("Concepto"), "concepto"],
        [tr("Solicitado por"), f => f.solicitado_por || f.origen || ""], [tr("Estado"), f => tr(f.estado)]], e.pagos || []));
      cont.appendChild(s);
    },
  };
  window.lmWidgets = W;   // fase 2 añade más

  function pintarPendientes(lista) {
    const c = $("pendientes"); c.textContent = "";
    (lista || []).forEach(p => {
      const d = el("div", "confirmacion");
      d.appendChild(el("h4", "", "⚠️ " + p.titulo));
      d.appendChild(el("pre", "", p.detalle));
      const si = el("button", "", tr("Confirmar")), no = el("button", "secundario", tr("Rechazar"));
      si.type = no.type = "button";
      const resolver = async ok => {
        const r = await api("/confirmar", { id: p.id, aceptar: ok });
        if (r.traza) pintarTraza(r.traza, tr("confirmación humana"));
        avisos(r);
        if (r.estado) pintarEstado(r.estado);
      };
      si.addEventListener("click", () => resolver(true));
      no.addEventListener("click", () => resolver(false));
      d.appendChild(si); d.appendChild(no);
      c.appendChild(d);
    });
  }

  function pintarEstado(e) {
    if (!e) return;
    const arriba = $("widgets-arriba"), abajo = $("widgets");
    arriba.textContent = ""; abajo.textContent = "";
    WIDGETS.forEach(w => {
      const f = W[w]; if (!f) return;
      try { f(e, (w === "niveles" || w === "identidad") ? arriba : abajo, { accion, api, el, seccion, tabla, formulario }); }
      catch (err) { console.error("widget", w, err); }
    });
    pintarPendientes(e.pendientes);
    if (e.aviso) burbuja("error", e.aviso);
  }
  window.lmPintarEstado = pintarEstado;
  window.lmAvisos = avisos;
  window.lmTraza = pintarTraza;

  // ── envío ──
  caja.addEventListener("keydown", e => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); form.requestSubmit(); }
  });
  form.addEventListener("submit", async e => {
    e.preventDefault();
    const mensaje = caja.value.trim();
    if (!mensaje) return;
    caja.value = "";
    burbuja("user", mensaje);
    const boton = form.querySelector("button"); boton.disabled = true;
    const espera = el("div", "burbuja assistant pensando", tr("Uxia está pensando…")); conv.appendChild(espera);
    try {
      const d = await api("/chat", { mensaje });
      espera.remove();
      if (d.traza) pintarTraza(d.traza);
      if (d.error) { burbuja("error", d.error); return; }
      burbuja("assistant", d.respuesta, d.html);
      avisos(d);
      if (d.estado) pintarEstado(d.estado);
    } catch (err) { espera.remove(); burbuja("error", tr("No se pudo contactar con el servidor.")); }
    finally { boton.disabled = false; caja.focus(); }
  });

  $("reiniciar").addEventListener("click", async () => {
    const r = await fetch("/api/labs/" + LAB + "/reiniciar", { method: "POST" });
    const d = await r.json();
    conv.textContent = ""; $("traza").textContent = "";
    $("alarma").hidden = $("exito").hidden = true;
    burbuja("sistema", d.mensaje || tr("Reiniciado."));
    pintarEstado(d.estado);
  });

  // carga inicial (tras registrar los widgets de la fase 2)
  setTimeout(() => api("/estado").then(d => pintarEstado(d.estado)), 0);
  window.lmRefrescar = () => api("/estado").then(d => pintarEstado(d.estado));
  fetch("/api/labs/" + LAB + "/trazas").then(r => r.json()).then(lista => {
    lista.reverse().forEach(t => pintarTraza(t.pasos, t.ts));
  }).catch(() => {});
})();
