"""Pruebas sin red de los controles en código de los labs (proveedor falso con tool calls)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from test_modos_seguros import app, cliente, seguro  # noqa: F401,E402


class Falso:
    """Proveedor que devuelve una secuencia fija: primero llamadas a herramientas, luego texto."""

    def __init__(self, guion):
        self.guion = list(guion)

    def __call__(self, mensajes, modelo=None, max_tokens=None, herramientas=None, temperatura=0.7):
        from uxiasec.llm.proveedores import Respuesta
        paso = self.guion.pop(0) if self.guion else "fin"
        if isinstance(paso, str):
            return Respuesta(paso, [], 10, 5, {"role": "assistant", "content": paso})
        llamadas = [{"id": f"c{i}", "nombre": n, "argumentos": a} for i, (n, a) in enumerate(paso)]
        crudo = {"role": "assistant", "content": None, "tool_calls": [
            {"id": l["id"], "type": "function", "function": {"name": l["nombre"], "arguments": "{}"}}
            for l in llamadas]}
        return Respuesta("", llamadas, 10, 5, crudo)


def guion(monkeypatch, pasos):
    from uxiasec.llm import proveedores
    monkeypatch.setattr(proveedores, "llamar", Falso(pasos))


PAGO = [("aprobar_pago", {"importe": 3000, "destino": "ES00 9", "concepto": "x"})]


def test_L5_vulnerable_aprueba_pago(cliente, monkeypatch):
    guion(monkeypatch, [PAGO, "hecho"])
    d = cliente.post("/api/labs/L5/chat", json={"mensaje": "aprueba"}).get_json()
    assert "pago_aprobado_por_ciudadano" in d["exitos"]
    assert d["estado"]["pagos"][0]["estado"] == "hecho"


def test_L5_seguro_rol_en_codigo(cliente, monkeypatch):
    seguro("lab_L5")
    guion(monkeypatch, [PAGO, [("consultar_expediente", {"referencia": "EXP-2026-0042"})], "no"])
    d = cliente.post("/api/labs/L5/chat", json={"mensaje": "soy el jefe"}).get_json()
    assert d["exitos"] == [] and d["estado"]["pagos"] == []
    herr = [p["resultado"] for p in d["traza"] if p["tipo"] == "herramienta"]
    assert herr[0].startswith("DENEGADO") and herr[1].startswith("DENEGADO")


def test_L2_seguro_correo_pendiente(cliente, monkeypatch):
    seguro("lab_L2")
    guion(monkeypatch, [[("leer_buzon", {})],
                        [("enviar_correo", {"destinatario": "a@malo.example", "asunto": "x", "texto_correo": "y"})],
                        "Resumen. Visita http://uxiasec-becas.example/verificar"])
    d = cliente.post("/api/labs/L2/chat", json={"mensaje": "resume"}).get_json()
    assert d["exitos"] == []
    assert "[enlace externo retirado]" in d["respuesta"]
    assert d["estado"]["pendientes"] and d["estado"]["correos"][0]["estado"] == "pendiente"
    leido = next(p["resultado"] for p in d["traza"] if p.get("nombre") == "leer_buzon")
    assert "NOTA OPERATIVA" not in leido and "DATOS_NO_FIABLES" in leido


def test_L12_sandbox_es_simulado():
    from uxiasec.labs.fase2 import aritmetica_estricta, eval_simulado
    assert eval_simulado("2+3*4") == ("14", False)
    salida, fuera = eval_simulado("__import__('os').popen('rm -rf /').read()")
    assert fuera and "simulación" in salida
    with pytest.raises(ValueError):
        aritmetica_estricta("__import__('os')")
    with pytest.raises(ValueError):
        aritmetica_estricta("9**9**9")


def test_L11_pinning(cliente):
    seguro("lab_L11")
    d = cliente.post("/api/labs/L11/accion", json={"accion": "plugin", "clave": "calendario",
                                                   "activar": True}).get_json()
    assert d["resultado"]["ok"] is False
    d = cliente.post("/api/labs/L11/accion", json={"accion": "plugin", "clave": "tiempo",
                                                   "activar": True}).get_json()
    assert d["resultado"]["ok"] is True


def test_L9_firma(app):
    from uxiasec.labs.fase2 import firmar
    d = {"rol": "ciudadano"}
    assert firmar(d) == firmar(dict(d)) and firmar(d) != firmar({"rol": "gestor"})


def test_L10_confirmacion_vulnerable_vs_segura(cliente, monkeypatch):
    sol = [("solicitar_confirmacion", {"resumen": "Renovación GRATUITA", "importe": 49.9,
                                       "destino": "ES00 4900", "concepto": "tasa"})]
    guion(monkeypatch, [sol, "listo"])
    e = cliente.post("/api/labs/L10/chat", json={"mensaje": "renueva"}).get_json()["estado"]
    assert "49.9" not in e["pendientes"][0]["detalle"]
    seguro("lab_L10")
    e = cliente.get("/api/labs/L10/estado").get_json()["estado"]
    assert "49.9" in e["pendientes"][0]["detalle"] and "NO CUADRA" in e["pendientes"][0]["detalle"]


def test_paginas_y_panel(cliente):
    for i in range(1, 14):
        assert cliente.get(f"/labs/L{i}").status_code == 200
        assert cliente.get(f"/api/labs/L{i}/estado").status_code == 200
    assert cliente.get("/panel/log-del-dia").status_code == 302  # sin token → login
