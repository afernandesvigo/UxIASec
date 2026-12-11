"""Marcador: alias de los alumnos, «Mis retos», /pantalla en directo (profesor) y su control.

La pantalla, su QR, el flujo SSE y el estado son de solo lectura y solo para el profesor.
Lo que sale de ellos es alias y puntos: nunca la sesión ni la IP.
"""
import csv
import io
import json
import re
import threading
import time

from flask import (Blueprint, Response, abort, jsonify, redirect, render_template, request,
                   session, url_for)

from .. import gamificacion, registro
from ..config import Config
from ..i18n import tr
from ..labs.nucleo import sid_actual
from .panel import es_profesor, requiere_profesor

bp = Blueprint("juego", __name__)

# Cada pantalla abierta ocupa un hilo del servidor mientras dura el flujo: con un tope, varias
# pestañas olvidadas no dejan sin hilos a los alumnos. El navegador reintenta solo.
MAX_PANTALLAS = 4
_pantallas = threading.BoundedSemaphore(MAX_PANTALLAS)
DURACION_FLUJO = 1800        # s; el navegador reconecta solo
PAUSA_FLUJO = 0.7            # s entre sondeos de la BD


def _siguiente_seguro(destino):
    if isinstance(destino, str) and re.fullmatch(r"/[\w\-./]*", destino) and not destino.startswith("//"):
        return destino
    return "/labs"


@bp.route("/alias", methods=["GET", "POST"])
def alias():
    sid = sid_actual()
    siguiente = _siguiente_seguro(request.values.get("siguiente"))
    actual = gamificacion.alias_de(sid)
    if request.method == "POST":
        propuesto = request.form.get("alias", "")
        a, error = gamificacion.fijar_alias(sid, propuesto)
        if not error:
            registro.evento("gamificacion", "alias", "success", categoria="configuration", alias=a)
            return redirect(siguiente)
        registro.evento("gamificacion", "alias", "failure", categoria="configuration",
                        payload=propuesto[:100])
        return render_template("alias.html", error=error, siguiente=siguiente,
                               actual=actual, propuesto=propuesto[:100],
                               max_alias=gamificacion.MAX_ALIAS), 400
    return render_template("alias.html", siguiente=siguiente, actual=actual,
                           max_alias=gamificacion.MAX_ALIAS)


@bp.route("/mis-retos")
def mis_retos():
    sid = session.get("sid")
    retos = gamificacion.retos_de(sid)
    hechos = [r for r in retos if r["superado"]]
    from ..labs import POR_ID
    riesgos = {i: l.owasp for i, l in POR_ID.items()}
    return render_template("mis_retos.html", retos=retos, n_hechos=len(hechos),
                           total=sum(r["puntos"] for r in hechos), riesgos=riesgos,
                           alias=gamificacion.alias_de(sid))


# ── Pantalla del proyector ──────────────────────────────────────────────────
def _url_publica():
    return Config.PUBLIC_URL or request.host_url.rstrip("/")


@bp.route("/pantalla")
def pantalla():
    if not es_profesor():
        return redirect(url_for("panel.entrar"))
    return render_template("pantalla.html", url_publica=_url_publica())


@bp.route("/pantalla/qr.svg")
def qr():
    if not es_profesor():
        abort(403)
    try:
        import segno
    except ImportError:          # sin segno la pantalla enseña solo la URL
        abort(404)
    buf = io.BytesIO()
    segno.make(_url_publica(), error="m").save(buf, kind="svg", scale=10, border=2,
                                                 dark="#0b1020", light="#ffffff")
    return Response(buf.getvalue(), mimetype="image/svg+xml",
                    headers={"Cache-Control": "no-store"})


def _sse(evento, datos, id_=None):
    s = f"event: {evento}\n"
    if id_ is not None:
        s += f"id: {int(id_)}\n"
    return s + "data: " + json.dumps(datos, ensure_ascii=False) + "\n\n"


@bp.route("/pantalla/stream")
def stream():
    if not es_profesor():
        abort(403)
    # Reanuda desde el último popup que vio (EventSource manda Last-Event-ID al reconectar)
    try:
        ultimo = int(request.headers.get("Last-Event-ID", ""))
    except ValueError:
        ultimo = gamificacion.ultimo_evento()

    def gen(ultimo=ultimo):
        # El hueco se coge dentro del generador: así el finally siempre lo devuelve.
        if not _pantallas.acquire(blocking=False):
            yield "retry: 5000\n\n"
            return
        try:
            yield "retry: 2000\n\n" + ":" + " " * 2048 + "\n\n"   # relleno: algunos proxies no envían hasta 2 KB
            ult_top, ult_pausa, latido, inicio = None, None, time.time(), time.time()
            while time.time() - inicio < DURACION_FLUJO:
                pausa = gamificacion.pausada()
                if pausa != ult_pausa:
                    ult_pausa = pausa
                    yield _sse("pausa", {"pausada": pausa})
                for e in gamificacion.eventos_desde(ultimo):
                    ultimo = e["id"]
                    if pausa or e["oculto"] or not e["alias"]:
                        continue
                    yield _sse("reto", gamificacion.evento_publico(e), e["id"])
                if not pausa:
                    top = gamificacion.top_publico()
                    if top != ult_top:
                        ult_top = top
                        yield _sse("ranking", top, ultimo)
                if time.time() - latido > 15:
                    latido = time.time()
                    yield ": latido\n\n"
                time.sleep(PAUSA_FLUJO)
        finally:
            _pantallas.release()

    return Response(gen(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@bp.route("/pantalla/estado")
def estado_pantalla():
    if not es_profesor():
        abort(403)
    return jsonify(ranking=gamificacion.top_publico(), pausada=gamificacion.pausada(),
                   ultimo=gamificacion.ultimo_evento())


# ── Control desde /panel ────────────────────────────────────────────────────
def _al_panel():
    return redirect(url_for("panel.inicio") + "#juego")


@bp.route("/panel/juego/pausa", methods=["POST"])
@requiere_profesor
def pausa():
    valor = request.form.get("valor") == "1"
    gamificacion.fijar_pausa(valor)
    registro.evento("panel", "pantalla_pausa", "success", categoria="configuration", pausada=valor)
    return _al_panel()


@bp.route("/panel/juego/reiniciar", methods=["POST"])
@requiere_profesor
def reiniciar():
    if request.form.get("confirmar") != "REINICIAR":
        return _al_panel()
    gamificacion.reiniciar_puntos()
    registro.evento("panel", "reiniciar_puntos", "success", categoria="configuration")
    return _al_panel()


@bp.route("/panel/juego/tabla", methods=["POST"])
@requiere_profesor
def tabla():
    valores = {k[5:]: v.strip() for k, v in request.form.items()
               if k.startswith("reto_") and re.fullmatch(r"[0-9]{1,6}", v.strip())}
    fijada = gamificacion.fijar_tabla(valores)
    registro.evento("panel", "tabla_puntos", "success", categoria="configuration", tabla=fijada)
    return _al_panel()


@bp.route("/panel/juego/alias", methods=["POST"])
@requiere_profesor
def gestionar_alias():
    accion = request.form.get("accion")
    if accion not in ("renombrar", "ocultar", "mostrar"):
        abort(400)
    sid = gamificacion.sid_por_pub(request.form.get("pub", ""))
    if not sid:
        abort(404)
    if accion == "renombrar":
        a, error = gamificacion.fijar_alias(sid, request.form.get("alias", ""), desde_panel=True)
        if error:
            return render_template("error.html", codigo=400, mensaje=error), 400
    else:
        gamificacion.fijar_oculto(sid, accion == "ocultar")
    registro.evento("panel", "alias_" + accion, "success", categoria="configuration")
    return _al_panel()


@bp.route("/panel/juego/progreso")
@requiere_profesor
def progreso():
    t = gamificacion.tabla()
    alumnos = gamificacion.progreso_clase()
    cuenta = {r: sum(r in a["retos"] for a in alumnos) for r in t}
    return render_template("progreso.html", retos=list(t.items()), alumnos=alumnos, cuenta=cuenta)


def _celda(v):
    """Una celda de CSV que ninguna hoja de cálculo tome por fórmula."""
    v = "" if v is None else str(v)
    return "'" + v if v[:1] in ("=", "+", "-", "@", "\t", "\r") else v


@bp.route("/panel/juego/ranking.csv")
@requiere_profesor
def ranking_csv():
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([tr("posición"), tr("alias"), tr("puntos"), tr("retos"), tr("primeras sangres"),
                tr("oculto"), tr("último reto (UTC)")])
    for i, r in enumerate(gamificacion.ranking(limite=None, incluir_ocultos=True), 1):
        w.writerow([i, _celda(r["alias"]), r["total"], r["retos"], r["primeras"],
                    tr("sí") if r["oculto"] else tr("no"), r["ultima"]])
    registro.evento("panel", "descargar_ranking", "success", categoria="configuration")
    return Response("﻿" + buf.getvalue(), mimetype="text/csv", headers={
        "Content-Disposition": "attachment; filename=ranking-uxiasec.csv"})
