"""Log de eventos en JSON Lines con campos estilo ECS, listo para un SIEM.

Cada línea es un evento: login, búsqueda, mensaje del buzón, petición al chatbot,
alarma de canario, 429 por límite de peticiones, cambio de interruptor...
"""
import json
from collections import deque
import threading
from datetime import datetime, timezone

from flask import has_request_context, request, session

from . import db
from .config import Config

_cerrojo = threading.Lock()
MAX_PAYLOAD = 2000


def _ahora():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def evento(modulo, accion, resultado, categoria="web", payload=None, modo_seguro=None,
           alerta=None, **extra):
    ev = {
        "@timestamp": _ahora(),
        "event": {"module": "uxiasec", "category": categoria, "action": accion,
                  "outcome": resultado},
        "uxiasec": {"modulo": modulo, "modo_seguro": modo_seguro},
    }
    if has_request_context():
        ev["source"] = {"ip": request.remote_addr}
        ev["http"] = {"request": {"method": request.method}}
        ev["url"] = {"path": request.path}
        ev["user_agent"] = {"original": request.headers.get("User-Agent", "")[:300]}
        if session.get("usuario"):
            ev["user"] = {"name": session["usuario"]}
    if payload is not None:
        ev["uxiasec"]["payload"] = str(payload)[:MAX_PAYLOAD]
    if alerta:
        ev["uxiasec"]["alerta"] = alerta
        ev["event"]["kind"] = "alert"
    if extra:
        ev["uxiasec"].update(extra)

    linea = json.dumps(ev, ensure_ascii=False)
    with _cerrojo:
        Config.LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(Config.LOG_FILE, "a", encoding="utf-8") as f:
            f.write(linea + "\n")
    if alerta:
        _guardar_alarma(ev, alerta)
    return ev


def _guardar_alarma(ev, alerta):
    with db.conectar() as con:
        con.execute("INSERT INTO alarmas (ts, tipo, detalle, ip) VALUES (?,?,?,?)",
                    (ev["@timestamp"], alerta, ev["uxiasec"].get("payload", "")[:500],
                     ev.get("source", {}).get("ip", "")))


def ultimas_lineas(n=200):
    if not Config.LOG_FILE.exists():
        return []
    with open(Config.LOG_FILE, encoding="utf-8") as f:
        lineas = list(deque(f, maxlen=n))
    return [l.rstrip("\n") for l in reversed(lineas)]
