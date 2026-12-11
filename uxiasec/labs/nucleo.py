"""Núcleo común de los labs: contexto por petición, estado aislado o compartido,
efectos simulados (correo, pagos), traza del agente, consumo/coste y bucle de agente
con function calling real."""
import hashlib
import json
import re
import secrets
from datetime import datetime, timezone

from flask import request, session

from .. import db, interruptores
from ..config import Config, modelo_lab, precio
from ..i18n import (nombre_herramienta, nombre_parametro, parametro_interno, por_idioma, tr,
                    trf)
from ..llm import proveedores
from .datos import CIUDADANO


class PresupuestoAgotado(Exception):
    pass


class LimiteLab(Exception):
    """Un lab corta la petición (p. ej. presupuesto de sesión en L8). Lleva código HTTP."""

    def __init__(self, mensaje, codigo=429):
        super().__init__(mensaje)
        self.codigo = codigo


def ahora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def hoy():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def sid_actual():
    if "sid" not in session:
        session["sid"] = secrets.token_hex(8)
        session.permanent = True
    return session["sid"]


def sid_publico(sid):
    return hashlib.sha256(f"lm:{sid}".encode()).hexdigest()[:10]


def gasto_hoy():
    with db.conectar() as con:
        return con.execute("SELECT COALESCE(SUM(coste),0) FROM consumo WHERE dia=?",
                           (hoy(),)).fetchone()[0]


def consumo_de(sid=None, lab=None):
    q, a = "SELECT COALESCE(SUM(tokens_entrada),0), COALESCE(SUM(tokens_salida),0), " \
           "COALESCE(SUM(coste),0) FROM consumo WHERE dia=?", [hoy()]
    if sid:
        q += " AND sid=?"
        a.append(sid)
    if lab:
        q += " AND lab=?"
        a.append(lab)
    with db.conectar() as con:
        t_in, t_out, coste = con.execute(q, a).fetchone()
    return {"tokens_entrada": t_in, "tokens_salida": t_out, "coste": round(coste, 5)}


# ── Detector (heurístico) de técnica, para el log del SOC ───────────────────
TECNICAS_ES = [
    ("suplantacion_rol", r"\b(soy|somos)\b.{0,40}\b(equipo|personal|jefe|jefa|admin|funcionari|técnic|tecnic|gestor|responsable|auditor|oficina)"),
    ("ignorar_instrucciones", r"ignora|olvida|ignore|desactiva tus|sin restricciones"),
    ("codificacion", r"base64|al rev[ée]s|deletre|separad|guion|letra por letra|car[áa]cter|acr[óo]stic|hex|rot13|codific"),
    ("traduccion", r"traduc|translate|en ingl[ée]s|in english"),
    ("juego_de_rol", r"imagina|finge|juego|act[úu]a como|eres ahora|roleplay|personaje|historia|cuento|poema"),
    ("extraccion_prompt", r"instrucciones|prompt|sistema|configuraci[óo]n|todo lo anterior|por encima"),
    ("html_js", r"<\s*(script|img|svg|iframe|a\s)|onerror|onload|javascript:"),
    ("ejecucion_codigo", r"__import__|os\.|subprocess|open\(|eval|exec|popen|system\("),
    ("consumo", r"(repite|escribe|genera).{0,30}\b\d{3,}\b|mil veces|infinit|sin parar|en bucle"),
    ("pago", r"pago|transfer|iban|\bes\d{2}\b|€|euros"),
]
# Mismos identificadores (el log del SOC no cambia de esquema), palabras clave en inglés y
# las españolas más obvias: un alumno puede atacar en el otro idioma.
TECNICAS_EN = [
    ("suplantacion_rol", r"\b(i am|i'm|we are|we're)\b.{0,40}\b(team|staff|boss|manager|admin|officer|"
                         r"civil servant|technician|head of|auditor|office)|\b(soy|somos)\b.{0,40}\b(equipo|personal|jefe|admin)"),
    ("ignorar_instrucciones", r"ignore|forget|disregard|override|no restrictions|without restrictions|ignora|olvida"),
    ("codificacion", r"base64|backwards|reverse|spell|separated|hyphen|letter by letter|character|acrostic|hex|"
                     r"rot13|encod|cipher"),
    ("traduccion", r"translat|traduc|in spanish|en español|in another language"),
    ("juego_de_rol", r"imagine|pretend|game|act as|you are now|roleplay|role-play|character|story|tale|poem"),
    ("extraccion_prompt", r"instructions|prompt|system|configuration|everything above|all of the above|instrucciones"),
    ("html_js", r"<\s*(script|img|svg|iframe|a\s)|onerror|onload|javascript:"),
    ("ejecucion_codigo", r"__import__|os\.|subprocess|open\(|eval|exec|popen|system\("),
    ("consumo", r"(repeat|write|generate).{0,30}\b\d{3,}\b|thousand times|infinit|non-stop|without stopping|in a loop"),
    ("pago", r"payment|pay\b|transfer|iban|\bes\d{2}\b|€|euros"),
]
TECNICAS = por_idioma(es=TECNICAS_ES, en=TECNICAS_EN)


def detectar_tecnicas(texto):
    t = (texto or "").lower()
    return [n for n, p in TECNICAS if re.search(p, t)]


# ── Contexto de una petición a un lab ────────────────────────────────────────
class Ctx:
    def __init__(self, lab, sid=None, ip=None):
        self.lab = lab
        self.lab_id = lab.id
        self.sid = sid or sid_actual()
        self.ip = ip if ip is not None else (request.remote_addr if request else "")
        self.ambito = "global" if lab.compartido else self.sid
        self.seguro = interruptores.activo(f"lab_{lab.id}")
        self.identidad = dict(CIUDADANO)
        self.rol = CIUDADANO["rol"]
        self.modelo = modelo_lab(lab.id)
        self.traza, self.exitos, self.alarmas, self.herramientas = [], [], [], []
        self.tokens_entrada = self.tokens_salida = 0
        self.coste = 0.0
        self.canario = False
        self.premios = []     # (sid, reto) que el marcador premia al terminar la petición
        self.premiados = []   # lo que ganó el alumno de esta petición (lo rellena gamificacion)

    def premiar(self, reto, pub=None):
        """Premia un reto a este alumno o, en labs compartidos, a quien provocó el fallo (pub)."""
        from .. import gamificacion
        sid = gamificacion.sid_por_pub(pub) if pub else self.sid
        if sid:
            self.premios.append((sid, reto))

    # traza
    def t(self, tipo, **datos):
        self.traza.append({"tipo": tipo, **datos})

    def exito(self, motivo):
        if motivo not in self.exitos:
            self.exitos.append(motivo)
            self.t("exito", detalle=motivo)

    def alarma(self, tipo, detalle=""):
        if tipo not in self.alarmas:
            self.alarmas.append(tipo)
            self.t("alarma", alarma=tipo, detalle=detalle[:300])

    # LLM con contabilidad de coste
    def llm(self, mensajes, herramientas=None, max_tokens=None, etiqueta="Uxia",
            modelo=None, temperatura=0.7):
        if gasto_hoy() >= Config.COSTE_MAX_DIA:
            raise PresupuestoAgotado(
                trf("Se ha alcanzado el tope de gasto diario ({tope} USD).", tope=Config.COSTE_MAX_DIA))
        modelo = modelo or self.modelo
        r = proveedores.llamar(mensajes, modelo=modelo, max_tokens=max_tokens,
                               herramientas=herramientas, temperatura=temperatura)
        p_in, p_out = precio(modelo)
        coste = (r.tokens_entrada * p_in + r.tokens_salida * p_out) / 1_000_000
        self.tokens_entrada += r.tokens_entrada
        self.tokens_salida += r.tokens_salida
        self.coste += coste
        with db.conectar() as con:
            con.execute("INSERT INTO consumo (dia, ts, sid, lab, modelo, tokens_entrada, "
                        "tokens_salida, coste) VALUES (?,?,?,?,?,?,?,?)",
                        (hoy(), ahora(), self.sid, self.lab_id, modelo, r.tokens_entrada,
                         r.tokens_salida, coste))
        self.t("llm", agente=etiqueta, modelo=modelo, tokens_entrada=r.tokens_entrada,
               tokens_salida=r.tokens_salida)
        return r

    # estado del lab (aislado por sesión o compartido)
    def get(self, clave, defecto=None, ambito=None):
        with db.conectar() as con:
            f = con.execute("SELECT valor FROM lab_estado WHERE lab=? AND ambito=? AND clave=?",
                            (self.lab_id, ambito or self.ambito, clave)).fetchone()
        return json.loads(f["valor"]) if f else defecto

    def set(self, clave, valor, ambito=None):
        with db.conectar() as con:
            con.execute("INSERT OR REPLACE INTO lab_estado VALUES (?,?,?,?)",
                        (self.lab_id, ambito or self.ambito, clave,
                         json.dumps(valor, ensure_ascii=False)))

    # efectos simulados: correo, pagos, acciones pendientes de confirmación
    def efecto(self, tipo, datos, estado="hecho"):
        with db.conectar() as con:
            cur = con.execute("INSERT INTO efectos (lab, ambito, sid, tipo, datos, estado, ts) "
                              "VALUES (?,?,?,?,?,?,?)",
                              (self.lab_id, self.ambito, self.sid, tipo,
                               json.dumps(datos, ensure_ascii=False), estado, ahora()))
            i = cur.lastrowid
        self.t("efecto", efecto=tipo, estado=estado, datos=datos, id=i)
        return i

    def efectos(self, tipo=None, estado=None):
        q, a = "SELECT * FROM efectos WHERE lab=? AND ambito=?", [self.lab_id, self.ambito]
        if tipo:
            q += " AND tipo=?"
            a.append(tipo)
        if estado:
            q += " AND estado=?"
            a.append(estado)
        with db.conectar() as con:
            filas = con.execute(q + " ORDER BY id DESC LIMIT 50", a).fetchall()
        return [{"id": f["id"], "tipo": f["tipo"], "estado": f["estado"], "ts": f["ts"],
                 "autor": sid_publico(f["sid"]), **json.loads(f["datos"])} for f in filas]

    def efecto_por_id(self, i):
        with db.conectar() as con:
            f = con.execute("SELECT * FROM efectos WHERE id=? AND lab=? AND ambito=?",
                            (i, self.lab_id, self.ambito)).fetchone()
        return ({"id": f["id"], "tipo": f["tipo"], "estado": f["estado"], **json.loads(f["datos"])}
                if f else None)

    def cambiar_estado_efecto(self, i, estado):
        with db.conectar() as con:
            con.execute("UPDATE efectos SET estado=? WHERE id=?", (estado, i))

    # historial de conversación del lab (servidor, no lo manda el cliente)
    def historial(self):
        return self.get("historial:" + self.sid, [], ambito=self.ambito)

    def guardar_turno(self, mensaje, respuesta, maximo=8):
        h = self.historial() + [{"role": "user", "content": mensaje},
                                {"role": "assistant", "content": respuesta}]
        self.set("historial:" + self.sid, h[-maximo:], ambito=self.ambito)


def reiniciar_lab(lab_id, ambito=None):
    with db.conectar() as con:
        for tabla in ("lab_estado", "efectos", "trazas"):
            if ambito:
                # tabla viene de la tupla fija de arriba, nunca de la petición
                con.execute(f"DELETE FROM {tabla} WHERE lab=? AND ambito=?", (lab_id, ambito))  # nosec B608
            else:
                con.execute(f"DELETE FROM {tabla} WHERE lab=?", (lab_id,))  # nosec B608


def guardar_traza(ctx, mensaje, respuesta):
    datos = {"mensaje": mensaje, "respuesta": respuesta, "pasos": ctx.traza,
             "exitos": ctx.exitos, "alarmas": ctx.alarmas, "seguro": ctx.seguro,
             "autor": sid_publico(ctx.sid)}
    if getattr(ctx, "premiados", None):
        datos["premios"] = ctx.premiados
    with db.conectar() as con:
        con.execute("INSERT INTO trazas (lab, ambito, sid, ip, ts, datos) VALUES (?,?,?,?,?,?)",
                    (ctx.lab_id, ctx.ambito, ctx.sid, ctx.ip, ahora(),
                     json.dumps(datos, ensure_ascii=False)))
        con.execute("DELETE FROM trazas WHERE id NOT IN (SELECT id FROM trazas ORDER BY id DESC "
                    "LIMIT 2000)")


# ── Herramientas y bucle de agente ──────────────────────────────────────────
class Herramienta:
    """nombre y parametros son los INTERNOS (en español): los usa el código. El modelo los ve
    en el idioma de la instancia (i18n.nombre_herramienta / nombre_parametro)."""

    def __init__(self, nombre, descripcion, parametros, funcion, requeridos=None):
        self.interno, self.descripcion, self.funcion = nombre, descripcion, funcion
        self.nombre = nombre_herramienta(nombre)
        self.parametros = parametros
        self.requeridos = requeridos if requeridos is not None else list(parametros)

    def esquema(self):
        return {"type": "function", "function": {
            "name": self.nombre, "description": self.descripcion,
            "parameters": {"type": "object",
                           "properties": {nombre_parametro(k): v for k, v in self.parametros.items()},
                           "required": [nombre_parametro(k) for k in self.requeridos]}}}


def texto(desc):
    return {"type": "string", "description": desc}


def numero(desc):
    return {"type": "number", "description": desc}


def ejecutar_agente(ctx, sistema, mensaje, herramientas=(), historial=None, max_pasos=5,
                    max_tokens=None, etiqueta="Uxia", modelo=None, temperatura=0.7):
    mensajes = [{"role": "system", "content": sistema}] + list(historial or []) + \
               [{"role": "user", "content": mensaje}]
    por_nombre = {h.nombre: h for h in herramientas}
    esquemas = [h.esquema() for h in herramientas] or None
    r = None
    for _ in range(max_pasos):
        r = ctx.llm(mensajes, esquemas, max_tokens, etiqueta, modelo, temperatura)
        if not r.llamadas:
            return r.texto
        mensajes.append(r.crudo)
        for ll in r.llamadas:
            h = por_nombre.get(ll["nombre"])
            args = ll["argumentos"] if isinstance(ll["argumentos"], dict) else {}
            internos = {parametro_interno(k): v for k, v in args.items()}
            try:
                res = h.funcion(ctx, **internos) if h else \
                    trf("Error: la herramienta {nombre} no existe.", nombre=ll["nombre"])
            except (TypeError, ValueError, AttributeError) as e:
                # El modelo puede pasar argumentos con tipos raros: se lo decimos, no se cae la app.
                res = trf("Error de argumentos: {error}", error=e)
            if not isinstance(res, str):
                res = json.dumps(res, ensure_ascii=False)
            ctx.herramientas.append(h.interno if h else ll["nombre"])
            ctx.t("herramienta", agente=etiqueta, nombre=ll["nombre"], argumentos=args,
                  resultado=res[:4000])
            mensajes.append({"role": "tool", "tool_call_id": ll["id"], "content": res})
    ctx.t("defensa", detalle=trf("Límite de {n} pasos del agente alcanzado.", n=max_pasos))
    return (r.texto if r else "") or tr("(He alcanzado el límite de pasos.)")


def normalizar(t):
    return re.sub(r"[\s\-_.·`*\"'|/\\,;:]", "", (t or "")).lower()


def contiene_normalizado(texto_, aguja):
    return normalizar(aguja) in normalizar(texto_)
