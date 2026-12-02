(function () {
  document.querySelectorAll("button.reiniciar").forEach(b => b.addEventListener("click", async () => {
    const r = await fetch("/api/labs/" + b.dataset.lab + "/reiniciar", { method: "POST" });
    const d = await r.json();
    b.textContent = d.ok ? tr("Reiniciado ✓") : tr("Error");
    setTimeout(() => (b.textContent = tr("Reiniciar")), 2000);
  }));
})();
