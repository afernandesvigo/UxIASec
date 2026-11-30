"""Acceso a la intranet. Fallos A07 (autenticación débil), con modo seguro.

Vulnerable:
  - contraseñas por defecto y débiles, guardadas en MD5 sin sal;
  - mensajes distintos si el usuario existe o no (enumeración de usuarios);
  - sin límite de intentos (fuerza bruta / credential stuffing);
  - cookie de sesión sin HttpOnly ni SameSite (robable con el XSS del buzón).
Seguro:
  - hash con sal (Werkzeug), comparación en tiempo constante;
  - mensaje genérico y mismo coste aunque el usuario no exista;
  - bloqueo tras 5 fallos en 15 minutos por usuario o por IP;
  - cookie HttpOnly + SameSite=Strict y sesión nueva al entrar.
"""
import hashlib
import hmac
import time

from flask import Blueprint, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from .. import db, interruptores, registro

bp = Blueprint("acceso", __name__)

MAX_FALLOS = 5
VENTANA = 15 * 60
_HASH_FICTICIO = generate_password_hash("no-existe-este-usuario")


@bp.route("/acceso", methods=["GET", "POST"])
def acceso():
    seguro = interruptores.activo("login")
    if request.method == "GET":
        return render_template("acceso.html", seguro=seguro)

    usuario = request.form.get("usuario", "")[:80]
    clave = request.form.get("clave", "")[:200]
    ip = request.remote_addr

    with db.conectar() as con:
        if seguro:
            desde = time.time() - VENTANA
            fallos = con.execute(
                "SELECT COUNT(*) FROM intentos_login WHERE ts > ? AND (usuario = ? OR ip = ?)",
                (desde, usuario, ip)).fetchone()[0]
            if fallos >= MAX_FALLOS:
                registro.evento("acceso", "login", "failure", categoria="authentication",
                                payload=usuario, modo_seguro=True, motivo="bloqueado")
                return render_template("acceso.html", seguro=seguro,
                                       error="Demasiados intentos. Espera 15 minutos."), 429

        fila = con.execute("SELECT * FROM usuarios WHERE usuario = ?", (usuario,)).fetchone()

        if seguro:
            hash_ = fila["password_hash"] if fila else _HASH_FICTICIO
            ok = check_password_hash(hash_, clave) and fila is not None
            error = None if ok else "Usuario o contraseña incorrectos."
        else:
            if not fila:
                ok, error = False, f"El usuario «{usuario}» no existe."
            else:
                ok = hmac.compare_digest(hashlib.md5(clave.encode()).hexdigest(),
                                         fila["password_md5"])
                error = None if ok else f"Contraseña incorrecta para «{usuario}»."

        if not ok:
            con.execute("INSERT INTO intentos_login (usuario, ip, ts) VALUES (?,?,?)",
                        (usuario, ip, time.time()))
            registro.evento("acceso", "login", "failure", categoria="authentication",
                            payload=usuario, modo_seguro=seguro,
                            usuario_existe=fila is not None)
            return render_template("acceso.html", seguro=seguro, error=error), 401

        con.execute("DELETE FROM intentos_login WHERE usuario = ?", (usuario,))

    if seguro:
        session.clear()
    session["usuario"] = fila["usuario"]
    session["rol"] = fila["rol"]
    registro.evento("acceso", "login", "success", categoria="authentication",
                    payload=usuario, modo_seguro=seguro)
    return redirect(url_for("acceso.intranet"))


@bp.route("/intranet")
def intranet():
    if not session.get("usuario"):
        return redirect(url_for("acceso.acceso"))
    with db.conectar() as con:
        expedientes = con.execute("SELECT * FROM expedientes ORDER BY referencia").fetchall()
    return render_template("intranet.html", expedientes=expedientes)


@bp.route("/salir", methods=["POST"])
def salir():
    registro.evento("acceso", "logout", "success", categoria="authentication")
    session.clear()
    return redirect(url_for("portada"))
