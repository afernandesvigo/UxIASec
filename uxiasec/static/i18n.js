// Traducción en el navegador. base.html inyecta el catálogo del idioma de la instancia
// (vacío en español: tr() devuelve el mismo texto).
(function () {
  let T = {};
  try { T = JSON.parse(document.getElementById("i18n").textContent || "{}"); } catch (e) { T = {}; }
  const tiene = Object.prototype.hasOwnProperty;
  window.tr = s => (typeof s === "string" && tiene.call(T, s) ? T[s] : s);
  // Claves de un objeto de datos (correo, pago…) en el idioma de la instancia, para pintarlo.
  window.trClaves = o => {
    if (!o || typeof o !== "object" || Array.isArray(o)) return o;
    const r = {};
    Object.keys(o).forEach(k => { r[window.tr(k)] = typeof o[k] === "string" ? window.tr(o[k]) : o[k]; });
    return r;
  };
  window.LOCALE = document.documentElement.lang === "en" ? "en-GB" : "es-ES";
})();
