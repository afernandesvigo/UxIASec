"""Buzón ciudadano. Fallo A03 (XSS almacenado), con modo seguro.

Vulnerable: los mensajes se guardan tal cual y se pintan sin escapar (|safe).
Seguro: autoescape de Jinja y cabecera Content-Security-Policy (ver __init__.py).
"""
from datetime import datetime

from flask import Blueprint, redirect, render_template, request, url_for

from .. import db, interruptores, registro

bp = Blueprint("buzon", __name__)

MAX_MENSAJES = 200


@bp.route("/buzon", methods=["GET", "POST"])
def buzon():
    seguro = interruptores.activo("xss")
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()[:60] or "Anónimo"
        mensaje = request.form.get("mensaje", "").strip()[:1000]
        if mensaje:
            with db.conectar() as con:
                con.execute("INSERT INTO mensajes (nombre, mensaje, fecha, ip) VALUES (?,?,?,?)",
                            (nombre, mensaje, datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                             request.remote_addr))
                con.execute("DELETE FROM mensajes WHERE id NOT IN "
                            "(SELECT id FROM mensajes ORDER BY id DESC LIMIT ?)", (MAX_MENSAJES,))
            registro.evento("buzon", "mensaje_publicado", "success", payload=mensaje,
                            modo_seguro=seguro, nombre=nombre)
        return redirect(url_for("buzon.buzon"))

    with db.conectar() as con:
        mensajes = con.execute("SELECT * FROM mensajes ORDER BY id DESC").fetchall()
    return render_template("buzon.html", seguro=seguro, mensajes=mensajes)
