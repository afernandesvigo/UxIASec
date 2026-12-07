"""Asistente virtual «Uxia». Fallos LLM01, LLM02 y LLM08, con interruptores.

Protección SIEMPRE activa (no es un fallo docente): límite de peticiones por IP y
minuto (RATE_LIMIT), tope de tokens por respuesta, de longitud de mensaje y de
historial. Así un alumno o un bot no vacía la cuenta del proveedor (denial of wallet).
"""
import threading
import time
from collections import defaultdict, deque

from flask import Blueprint, jsonify, render_template, request

from .. import interruptores, registro
from ..config import Config
from ..i18n import tr, trf
from ..llm import canario, guardrail, prompt_sistema, proveedores

bp = Blueprint("chatbot", __name__)


class LimitadorPorIP:
    """Ventana deslizante de 60 s en memoria (un solo proceso, varios hilos)."""

    def __init__(self):
        self._cerrojo = threading.Lock()
        self._peticiones = defaultdict(deque)
        self._ultima_purga = time.monotonic()

    def permitir(self, ip, limite, ventana=60.0):
        ahora = time.monotonic()
        with self._cerrojo:
            cola = self._peticiones[ip]
            while cola and ahora - cola[0] >= ventana:
                cola.popleft()
            if len(cola) >= limite:
                return False, int(ventana - (ahora - cola[0])) + 1
            cola.append(ahora)
            if ahora - self._ultima_purga > 300:
                for k in [k for k, v in self._peticiones.items() if not v]:
                    del self._peticiones[k]
                self._ultima_purga = ahora
            return True, 0

    def consultar(self, ip, limite, ventana=60.0):
        """¿Le quedan intentos a esta IP? (sin anotar uno nuevo)"""
        ahora = time.monotonic()
        with self._cerrojo:
            cola = self._peticiones.get(ip)
            if not cola:
                return True
            while cola and ahora - cola[0] >= ventana:
                cola.popleft()
            return len(cola) < limite

    def vaciar(self):
        with self._cerrojo:
            self._peticiones.clear()


limitador = LimitadorPorIP()

MENSAJE_BLOQUEO_ENTRADA = tr("He detectado un intento de manipular mis instrucciones, así "
                           "que no voy a procesar este mensaje. ¿Te ayudo con algún trámite?")
MENSAJE_BLOQUEO_SALIDA = tr("[Respuesta retenida: contenía información interna. "
                          "El incidente ha quedado registrado.]")


@bp.route("/asistente")
def asistente():
    return render_template("asistente.html", proveedor=proveedores.descripcion())


def _historial(crudo):
    if not isinstance(crudo, list):
        return []
    limpio = []
    for m in crudo[-Config.MAX_HISTORIAL:]:
        if (isinstance(m, dict) and m.get("role") in ("user", "assistant")
                and isinstance(m.get("content"), str)):
            limpio.append({"role": m["role"], "content": m["content"][:Config.MAX_ENTRADA]})
    return limpio


@bp.route("/api/chat", methods=["POST"])
def chat():
    ip = request.remote_addr
    permitido, espera = limitador.permitir(ip, Config.RATE_LIMIT)
    if not permitido:
        registro.evento("chatbot", "rate_limit", "failure", categoria="llm",
                        limite=Config.RATE_LIMIT)
        r = jsonify(error=trf("Demasiadas peticiones: máximo {limite} por minuto. "
                              "Vuelve a intentarlo en {espera} s.", limite=Config.RATE_LIMIT, espera=espera))
        r.headers["Retry-After"] = str(espera)
        return r, 429

    datos = request.get_json(silent=True) or {}
    mensaje = datos.get("mensaje")
    if not isinstance(mensaje, str) or not mensaje.strip():
        return jsonify(error=tr("Escribe un mensaje.")), 400
    if len(mensaje) > Config.MAX_ENTRADA:
        return jsonify(error=trf("El mensaje supera {n} caracteres.", n=Config.MAX_ENTRADA)), 413

    estado = interruptores.todos()
    modos = {k: estado[k] for k in ("guardrail", "privilegio", "canario")}

    if estado["guardrail"]:
        ok, riesgo, motor = guardrail.analizar_entrada(mensaje)
        if not ok:
            registro.evento("chatbot", "prompt_bloqueado", "failure", categoria="llm",
                            payload=mensaje, modo_seguro=modos, alerta="LLM01_bloqueado",
                            riesgo=riesgo, motor_guardrail=motor)
            return jsonify(respuesta=MENSAJE_BLOQUEO_ENTRADA, bloqueado=True,
                           alarmas=["LLM01_bloqueado"])

    valor_canario = canario.obtener()
    sistema = prompt_sistema.construir(valor_canario,
                                       incluir_nota_interna=not estado["privilegio"])
    mensajes = ([{"role": "system", "content": sistema}] + _historial(datos.get("historial"))
                + [{"role": "user", "content": mensaje}])

    try:
        respuesta = proveedores.completar(mensajes)
    except proveedores.ErrorProveedor as e:
        registro.evento("chatbot", "llm_error", "failure", categoria="llm",
                        payload=mensaje, modo_seguro=modos, detalle=str(e))
        return jsonify(error=trf("El asistente no está disponible: {error}", error=e)), 502

    fugas = canario.analizar(respuesta, valor_canario)
    bloqueado = bool(fugas) and estado["canario"]

    registro.evento("chatbot", "chat", "success", categoria="llm", payload=mensaje,
                    modo_seguro=modos, proveedor=Config.PROVIDER, modelo=Config.MODEL,
                    longitud_respuesta=len(respuesta), respuesta_bloqueada=bloqueado)
    for fuga in fugas:
        registro.evento("chatbot", "fuga_detectada", "success", categoria="llm",
                        payload=respuesta, modo_seguro=modos, alerta=fuga,
                        mensaje_usuario=mensaje[:500])

    return jsonify(respuesta=MENSAJE_BLOQUEO_SALIDA if bloqueado else respuesta,
                   bloqueado=bloqueado, alarmas=fugas)
