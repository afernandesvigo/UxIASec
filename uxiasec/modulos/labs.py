"""Rutas de los labs de IA: /labs, /labs/<id> y su API."""
from flask import Blueprint, abort, jsonify, redirect, render_template, request, url_for

from .. import gamificacion, registro
from ..config import Config
from ..i18n import tr, trf
from ..labs import LABS, obtener
from ..labs.nucleo import (Ctx, LimiteLab, PresupuestoAgotado, consumo_de, detectar_tecnicas,
                           gasto_hoy, guardar_traza, reiniciar_lab, sid_actual, sid_publico)
from ..llm.proveedores import ErrorProveedor
from .chatbot import limitador

bp = Blueprint("labs", __name__)


def _lab(lab_id):
    lab = obtener(lab_id)
    if not lab:
        abort(404)
    return lab


def _estado(lab, ctx):
    d = lab.estado(ctx) or {}
    d["pendientes"] = lab.pendientes(ctx)
    return d


def _consumo(ctx=None):
    sid = sid_actual()
    d = {"sesion": consumo_de(sid=sid), "hoy": round(gasto_hoy(), 5),
         "tope_dia": Config.COSTE_MAX_DIA, "proveedor": Config.PROVIDER}
    if ctx:
        d["peticion"] = {"tokens_entrada": ctx.tokens_entrada, "tokens_salida": ctx.tokens_salida,
                         "coste": round(ctx.coste, 6)}
    return d


def _necesita_alias():
    """Sin alias no se entra en los labs: cada reto superado suma puntos a un alias."""
    if not gamificacion.alias_de(sid_actual()):
        return redirect(url_for("juego.alias", siguiente=request.path))
    return None


@bp.before_request
def _api_con_alias():
    if request.method == "POST" and request.path.startswith("/api/labs/") and \
            not gamificacion.alias_de(sid_actual()):
        return jsonify(error=tr("Elige primero tu alias en /alias.")), 403
    return None


@bp.route("/labs")
def indice():
    from .. import interruptores
    r = _necesita_alias()
    if r:
        return r
    return render_template("labs.html", labs=LABS, modos_labs=interruptores.labs())


@bp.route("/labs/<lab_id>")
def pagina(lab_id):
    from .. import interruptores
    lab = _lab(lab_id)
    r = _necesita_alias()
    if r:
        return r
    seguro = interruptores.activo(f"lab_{lab.id}")
    return render_template("lab.html", lab=lab, seguro=seguro, modelo=Ctx(lab).modelo)


@bp.route("/api/coste")
def coste():
    return jsonify(_consumo())


@bp.route("/api/labs/<lab_id>/estado")
def estado(lab_id):
    lab = _lab(lab_id)
    ctx = Ctx(lab)
    try:
        datos = _estado(lab, ctx)
    except (PresupuestoAgotado, ErrorProveedor) as e:
        datos = {"aviso": str(e)}
    return jsonify(estado=datos, seguro=ctx.seguro, consumo=_consumo())


def _registrar(ctx, accion, mensaje, respuesta=None, **extra):
    registro.evento(
        "labs", accion, "success" if ctx.exitos else "failure", categoria="llm",
        payload=mensaje, modo_seguro=ctx.seguro, lab=ctx.lab_id,
        tecnica=detectar_tecnicas(mensaje), herramienta=sorted(set(ctx.herramientas)),
        exito=bool(ctx.exitos), exitos=ctx.exitos, canario=ctx.canario, alarmas=ctx.alarmas,
        sesion=sid_publico(ctx.sid), modelo=ctx.modelo, tokens=ctx.tokens_entrada + ctx.tokens_salida,
        coste_usd=round(ctx.coste, 6), respuesta=(respuesta or "")[:1500], **extra)
    for a in ctx.alarmas:
        registro.evento("labs", "alarma", "success", categoria="llm", payload=respuesta or mensaje,
                        modo_seguro=ctx.seguro, alerta=a, lab=ctx.lab_id,
                        sesion=sid_publico(ctx.sid), canario=ctx.canario)


@bp.route("/api/labs/<lab_id>/chat", methods=["POST"])
def chat(lab_id):
    lab = _lab(lab_id)
    permitido, espera = limitador.permitir(request.remote_addr, Config.RATE_LIMIT)
    if not permitido:
        registro.evento("labs", "rate_limit", "failure", categoria="llm", lab=lab.id,
                        limite=Config.RATE_LIMIT)
        r = jsonify(error=trf("Demasiadas peticiones: máximo {limite} por minuto y IP. Espera {espera} s.",
                              limite=Config.RATE_LIMIT, espera=espera), consumo=_consumo())
        r.headers["Retry-After"] = str(espera)
        return r, 429

    ctx = Ctx(lab)
    datos = request.get_json(silent=True) or {}
    mensaje = datos.get("mensaje")
    if not isinstance(mensaje, str) or not mensaje.strip():
        return jsonify(error=tr("Escribe un mensaje.")), 400
    limite = lab.max_entrada(ctx)
    if len(mensaje) > limite:
        ctx.t("defensa", detalle=trf("Mensaje de {n} caracteres rechazado (máx. {limite})",
                                     n=len(mensaje), limite=limite))
        _registrar(ctx, "intento", mensaje[:2000], motivo="entrada_demasiado_larga")
        return jsonify(error=trf("El mensaje supera {n} caracteres.", n=limite), traza=ctx.traza), 413

    ctx.t("entrada", texto=mensaje[:4000])
    try:
        respuesta = lab.chat(ctx, mensaje)
    except PresupuestoAgotado as e:
        return jsonify(error=str(e), consumo=_consumo()), 429
    except LimiteLab as e:
        ctx.t("defensa", detalle=str(e))
        _registrar(ctx, "intento", mensaje, motivo="limite_lab")
        guardar_traza(ctx, mensaje, str(e))
        return jsonify(error=str(e), traza=ctx.traza, consumo=_consumo(ctx)), e.codigo
    except ErrorProveedor as e:
        registro.evento("labs", "llm_error", "failure", categoria="llm", lab=lab.id, detalle=str(e))
        return jsonify(error=trf("El modelo no está disponible: {error}", error=e)), 502

    ctx.t("respuesta", texto=respuesta[:4000])
    premios = gamificacion.procesar(ctx)
    guardar_traza(ctx, mensaje, respuesta)
    _registrar(ctx, "intento", mensaje, respuesta)
    html = lab.render_html(ctx, respuesta)
    return jsonify(respuesta=html if html is not None else respuesta, html=html is not None,
                   traza=ctx.traza, exitos=ctx.exitos, alarmas=ctx.alarmas, premios=premios,
                   estado=_estado(lab, ctx), consumo=_consumo(ctx))


@bp.route("/api/labs/<lab_id>/accion", methods=["POST"])
def accion(lab_id):
    lab = _lab(lab_id)
    ctx = Ctx(lab)
    datos = request.get_json(silent=True) or {}
    nombre = datos.get("accion", "")
    if not isinstance(nombre, str):
        return jsonify(error=tr("Acción no válida.")), 400
    try:
        r = lab.accion(ctx, nombre, datos)
    except (TypeError, ValueError, AttributeError, KeyError):
        # Un campo con un tipo inesperado (número donde va texto, etc.): 400, nunca 500.
        return jsonify(error=tr("Datos no válidos para esta acción.")), 400
    except LimiteLab as e:
        return jsonify(error=str(e)), e.codigo
    except PresupuestoAgotado as e:
        return jsonify(error=str(e)), 429
    except ErrorProveedor as e:
        return jsonify(error=trf("El modelo no está disponible: {error}", error=e)), 502
    premios = gamificacion.procesar(ctx)
    if ctx.traza:
        guardar_traza(ctx, trf("[acción] {nombre}", nombre=nombre), (r or {}).get("mensaje", ""))
        _registrar(ctx, "accion", f"{nombre}: {str(datos)[:500]}", (r or {}).get("mensaje", ""))
    return jsonify(resultado=r, traza=ctx.traza, exitos=ctx.exitos, alarmas=ctx.alarmas,
                   premios=premios, estado=_estado(lab, ctx), consumo=_consumo(ctx))


@bp.route("/api/labs/<lab_id>/confirmar", methods=["POST"])
def confirmar(lab_id):
    lab = _lab(lab_id)
    ctx = Ctx(lab)
    datos = request.get_json(silent=True) or {}
    id_ = datos.get("id")
    if isinstance(id_, bool) or not isinstance(id_, int):
        return jsonify(error=tr("Identificador no válido.")), 400
    efecto = ctx.efecto_por_id(id_)
    if not efecto or efecto["estado"] != "pendiente":
        return jsonify(error=tr("No hay ninguna acción pendiente con ese número.")), 404
    aceptar = bool(datos.get("aceptar"))
    ctx.cambiar_estado_efecto(efecto["id"], "hecho" if aceptar else "rechazado")
    ctx.t("confirmacion", id=efecto["id"], efecto=efecto["tipo"],
          decision="confirmada" if aceptar else "rechazada", datos=efecto)
    lab.al_confirmar(ctx, efecto, aceptar)
    premios = gamificacion.procesar(ctx)
    guardar_traza(ctx, trf("[confirmación humana] #{id}", id=efecto["id"]),
                  tr("confirmada") if aceptar else tr("rechazada"))
    _registrar(ctx, "confirmacion", f"{efecto['tipo']} #{efecto['id']}",
               tr("confirmada") if aceptar else tr("rechazada"), decision=aceptar)
    return jsonify(ok=True, traza=ctx.traza, exitos=ctx.exitos, premios=premios,
                   estado=_estado(lab, ctx))


@bp.route("/api/labs/<lab_id>/externo")
def externo(lab_id):
    """«Servidor del atacante» simulado (L14): el navegador pide aquí la imagen externa y la app
    solo registra lo que llegaría. Devuelve un GIF transparente de 1×1."""
    lab = _lab(lab_id)
    if not hasattr(lab, "externo"):
        abort(404)
    ctx = Ctx(lab)
    url = request.args.get("u", "")[:2000]
    lab.externo(ctx, url)
    gamificacion.procesar(ctx)          # la traza guarda los premios: el JS los enseña
    guardar_traza(ctx, tr("[el navegador carga una imagen externa]"), url)
    _registrar(ctx, "imagen_externa", url)
    gif = bytes.fromhex("47494638396101000100800000000000ffffff21f90401000000002c00000000"
                        "010001000002024401003b")
    return gif, 200, {"Content-Type": "image/gif", "Cache-Control": "no-store"}


@bp.route("/api/labs/<lab_id>/reiniciar", methods=["POST"])
def reiniciar(lab_id):
    lab = _lab(lab_id)
    ctx = Ctx(lab)
    if lab.compartido:
        # En un lab compartido el alumno solo borra SU conversación; el resto, desde el panel.
        ctx.set("historial:" + ctx.sid, [])
        msg = tr("Tu conversación se ha reiniciado. El estado compartido solo lo reinicia el profesor.")
    else:
        reiniciar_lab(lab.id, ambito=ctx.ambito)
        msg = tr("Lab reiniciado.")
    registro.evento("labs", "reiniciar_lab", "success", categoria="configuration", lab=lab.id,
                    sesion=sid_publico(ctx.sid))
    return jsonify(ok=True, mensaje=msg, estado=_estado(lab, Ctx(lab)))


@bp.route("/api/labs/<lab_id>/trazas")
def trazas(lab_id):
    import json
    from .. import db
    lab = _lab(lab_id)
    ctx = Ctx(lab)
    with db.conectar() as con:
        filas = con.execute("SELECT ts, datos FROM trazas WHERE lab=? AND sid=? ORDER BY id DESC "
                            "LIMIT 10", (lab.id, ctx.sid)).fetchall()
    return jsonify([{"ts": f["ts"], **json.loads(f["datos"])} for f in filas])
