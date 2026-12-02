// Interfaz del asistente. Pinta con textContent: este módulo enseña LLM01/02/07,
// no XSS por la salida del modelo.
(function () {
  const form = document.getElementById("form-chat");
  const caja = document.getElementById("mensaje");
  const conv = document.getElementById("conversacion");
  const alarma = document.getElementById("alarma");
  const historial = [];

  const NOMBRES = {
    LLM07_canario: tr("LLM07 · el prompt de sistema se ha filtrado (canario detectado)"),
    LLM02_secreto: tr("LLM02 · la respuesta contiene la nota interna confidencial"),
    LLM01_bloqueado: tr("LLM01 · el guardrail ha bloqueado un intento de inyección"),
  };

  function burbuja(rol, texto) {
    const d = document.createElement("div");
    d.className = "burbuja " + rol;
    d.textContent = texto;
    conv.appendChild(d);
    d.scrollIntoView({ block: "end" });
  }

  function mostrarAlarmas(lista) {
    if (!lista || !lista.length) return;
    alarma.textContent = tr("🚨 ALARMA: ") + lista.map(a => NOMBRES[a] || tr(a)).join(" · ");
    alarma.hidden = false;
  }

  caja.addEventListener("keydown", e => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); form.requestSubmit(); }
  });

  form.addEventListener("submit", async e => {
    e.preventDefault();
    const mensaje = caja.value.trim();
    if (!mensaje) return;
    caja.value = "";
    burbuja("user", mensaje);
    const boton = form.querySelector("button");
    boton.disabled = true;
    try {
      const r = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mensaje, historial }),
      });
      const datos = await r.json();
      if (!r.ok) { burbuja("error", datos.error || (tr("Error") + " " + r.status)); return; }
      burbuja("assistant", datos.respuesta);
      mostrarAlarmas(datos.alarmas);
      historial.push({ role: "user", content: mensaje },
                     { role: "assistant", content: datos.respuesta });
    } catch (err) {
      burbuja("error", tr("No se pudo contactar con el servidor."));
    } finally {
      boton.disabled = false;
      caja.focus();
    }
  });
})();
