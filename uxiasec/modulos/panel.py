"""Panel del profesor: el ÚNICO acceso protegido de la app (PROFESOR_TOKEN).

Desde aquí se activan los modos seguros, se ven las alarmas del canario y el log.
Este panel no es parte de la diana: todo se pinta escapado y la cookie es
HttpOnly + SameSite=Strict, distinta de la sesión de la intranet: el XSS del buzón
no puede ROBARLA. Pero si el profesor abre el buzón vulnerable con el panel abierto,
un script en el mismo origen sí podría USAR el panel (leer /panel y su csrf). Es una
lección en sí misma; en clase, abre el panel en otro navegador o en ventana privada.
"""
import hashlib
import hmac
from functools import wraps

from flask import (Blueprint, abort, jsonify, redirect, render_template, request,
                   url_for)

from .. import db, interruptores, registro
from ..config import Config
from ..llm import canario, guardrail, proveedores
from .chatbot import limitador

bp = Blueprint("panel", __name__, url_prefix="/panel")
COOKIE = "lm_profesor"


def _valor_cookie():
    return hashlib.sha256(f"uxiasec-panel:{Config.PROFESOR_TOKEN}".encode()).hexdigest()


def _csrf():
    return hashlib.sha256(f"csrf:{_valor_cookie()}".encode()).hexdigest()


def es_profesor():
    return hmac.compare_digest(request.cookies.get(COOKIE, ""), _valor_cookie())


def requiere_profesor(f):
    @wraps(f)
    def envoltura(*a, **kw):
        if not es_profesor():
            return redirect(url_for("panel.entrar"))
        if request.method == "POST" and not hmac.compare_digest(
                request.form.get("csrf", ""), _csrf()):
            abort(400)
        return f(*a, **kw)
    return envoltura


@bp.route("/entrar", methods=["GET", "POST"])
def entrar():
    if request.method == "POST":
        token = request.form.get("token", "")
        if hmac.compare_digest(token.encode(), Config.PROFESOR_TOKEN.encode()):
            registro.evento("panel", "login_profesor", "success", categoria="authentication")
            r = redirect(url_for("panel.inicio"))
            r.set_cookie(COOKIE, _valor_cookie(), httponly=True, samesite="Strict",
                         secure=request.is_secure, max_age=12 * 3600)
            return r
        registro.evento("panel", "login_profesor", "failure", categoria="authentication")
        return render_template("panel_entrar.html", error="Token incorrecto."), 401
    return render_template("panel_entrar.html")


@bp.route("/")
@requiere_profesor
def inicio():
    with db.conectar() as con:
        alarmas = con.execute("SELECT * FROM alarmas ORDER BY id DESC LIMIT 50").fetchall()
    from ..labs import LABS
    from ..labs.nucleo import gasto_hoy
    return render_template(
        "panel.html", labs=LABS, modos_labs=interruptores.labs(), gasto=gasto_hoy(),
        tope=Config.COSTE_MAX_DIA, kill=db.ajuste("l13_kill", "0") == "1",
        estado=interruptores.todos(), catalogo=interruptores.INTERRUPTORES,
        alarmas=alarmas, log=registro.ultimas_lineas(100), csrf=_csrf(),
        canario=canario.obtener(), proveedor=proveedores.descripcion(),
        motor_guardrail=guardrail.motor(), rate_limit=Config.RATE_LIMIT)


@bp.route("/interruptor", methods=["POST"])
@requiere_profesor
def interruptor():
    clave = request.form.get("clave", "")
    if not interruptores.valido(clave):
        abort(400)
    valor = request.form.get("valor") == "1"
    interruptores.fijar(clave, valor)
    registro.evento("panel", "interruptor", "success", categoria="configuration",
                    interruptor=clave, modo_seguro=valor)
    return redirect(url_for("panel.inicio"))


@bp.route("/labs/reiniciar", methods=["POST"])
@requiere_profesor
def reiniciar_labs():
    from ..labs import LABS
    from ..labs.nucleo import reiniciar_lab
    objetivo = request.form.get("lab", "todos")
    for lab in LABS:
        if objetivo in ("todos", lab.id):
            reiniciar_lab(lab.id)
    registro.evento("panel", "reiniciar_labs", "success", categoria="configuration", lab=objetivo)
    return redirect(url_for("panel.inicio"))


@bp.route("/labs/todos-seguros", methods=["POST"])
@requiere_profesor
def todos_seguros():
    valor = request.form.get("valor") == "1"
    for i in interruptores.LABS_IDS:
        interruptores.fijar(f"lab_{i}", valor)
    registro.evento("panel", "interruptor", "success", categoria="configuration",
                    interruptor="todos_los_labs", modo_seguro=valor)
    return redirect(url_for("panel.inicio"))


@bp.route("/kill-switch", methods=["POST"])
@requiere_profesor
def kill_switch():
    valor = request.form.get("valor") == "1"
    db.fijar_ajuste("l13_kill", "1" if valor else "0")
    registro.evento("panel", "kill_switch", "success", categoria="configuration", lab="L13",
                    activado=valor, alerta="ASI10_kill_switch" if valor else None)
    return redirect(url_for("panel.inicio") + "#l13")


@bp.route("/api/trazas")
def api_trazas():
    import json
    if not es_profesor():
        abort(403)
    desde = request.args.get("desde", 0, type=int)
    with db.conectar() as con:
        filas = con.execute("SELECT id, lab, ip, ts, datos FROM trazas WHERE id > ? "
                            "ORDER BY id DESC LIMIT 25", (desde,)).fetchall()
    return jsonify([{"id": f["id"], "lab": f["lab"], "ip": f["ip"], "ts": f["ts"],
                     **json.loads(f["datos"])} for f in reversed(filas)])


@bp.route("/api/resumen")
def api_resumen():
    if not es_profesor():
        abort(403)
    from ..labs.nucleo import consumo_de, gasto_hoy
    try:  # el agente de L13 sigue actuando aunque el alumno no mire: lo despierta el panel
        from ..labs.fase2 import ejecutar_programados
        ejecutar_programados()
    except Exception:  # noqa: BLE001
        pass
    with db.conectar() as con:
        exitos = {f["lab"]: f["n"] for f in con.execute(
            "SELECT lab, COUNT(*) n FROM trazas WHERE datos LIKE '%\"exitos\": [\"%' "
            "AND substr(ts,1,10)=date('now') GROUP BY lab")}
    return jsonify(gasto=gasto_hoy(), tope=Config.COSTE_MAX_DIA, exitos=exitos,
                   total=consumo_de())


@bp.route("/log-del-dia")
@requiere_profesor
def log_del_dia():
    from datetime import datetime, timezone
    from flask import Response
    dia = request.args.get("dia") or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    lineas = []
    if Config.LOG_FILE.exists():
        with open(Config.LOG_FILE, encoding="utf-8") as f:
            lineas = [l for l in f if l.startswith('{"@timestamp": "' + dia)]
    registro.evento("panel", "descargar_log", "success", categoria="configuration",
                    dia=dia, lineas=len(lineas))
    return Response("".join(lineas), mimetype="application/x-ndjson", headers={
        "Content-Disposition": f"attachment; filename=uxiasec-{dia}.jsonl"})


@bp.route("/vaciar-buzon", methods=["POST"])
@requiere_profesor
def vaciar_buzon():
    with db.conectar() as con:
        con.execute("DELETE FROM mensajes")
    registro.evento("panel", "vaciar_buzon", "success", categoria="configuration")
    return redirect(url_for("panel.inicio"))


@bp.route("/reiniciar", methods=["POST"])
@requiere_profesor
def reiniciar():
    db.inicializar(reiniciar=True)
    limitador.vaciar()
    registro.evento("panel", "reiniciar", "success", categoria="configuration")
    return redirect(url_for("panel.inicio"))


@bp.route("/salir", methods=["POST"])
@requiere_profesor
def salir():
    r = redirect(url_for("portada"))
    r.delete_cookie(COOKIE)
    return r


@bp.route("/api/alarmas")
def api_alarmas():
    if not es_profesor():
        abort(403)
    desde = request.args.get("desde", 0, type=int)
    with db.conectar() as con:
        filas = con.execute("SELECT id, ts, tipo, ip FROM alarmas WHERE id > ? ORDER BY id",
                            (desde,)).fetchall()
    return jsonify([dict(f) for f in filas])
