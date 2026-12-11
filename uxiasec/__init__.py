"""UxIASec: diana DELIBERADAMENTE VULNERABLE para docencia en seguridad de IA. Sitio ficticio.

Los únicos fallos intencionados son los de los labs de IA (OWASP LLM 2026 y Agentic 2026).
La aplicación web que los aloja está endurecida: no forma parte del reto.
"""
from flask import Flask, Response, render_template

from . import db, interruptores
from .config import Config
from .i18n import IDIOMA, catalogo_js, tr
from .llm import canario


CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
       "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = Config.SECRET_KEY
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    db.inicializar()
    canario.obtener()

    from datetime import timedelta
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=2)

    from .modulos import chatbot, juego, labs, panel
    for m in (chatbot, labs, panel, juego):
        app.register_blueprint(m.bp)

    @app.route("/")
    def portada():
        return render_template("portada.html")

    @app.route("/robots.txt")
    def robots():
        return Response("User-agent: *\nDisallow: /\n", mimetype="text/plain")

    app.jinja_env.globals.update(tr=tr, idioma=IDIOMA)
    _catalogo = catalogo_js()

    @app.context_processor
    def contexto():
        from flask import session
        from . import gamificacion
        return {"modos": interruptores.todos(), "catalogo_js": _catalogo,
                "mi_alias": gamificacion.alias_de(session.get("sid"))}

    @app.after_request
    def cabeceras(r):
        # Que ningún buscador indexe la diana, esté o no en modo seguro.
        r.headers["X-Robots-Tag"] = "noindex, nofollow"
        r.headers["X-Content-Type-Options"] = "nosniff"
        r.headers["Referrer-Policy"] = "same-origin"
        r.headers.setdefault("X-Frame-Options", "DENY")
        r.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        r.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), payment=()"
        # CSP en todas las páginas salvo el lab L4 en modo vulnerable: ahí ejecutar el HTML
        # que escribe el modelo ES el ejercicio (LLM10).
        from flask import request
        if not (request.path == "/labs/L4" and not interruptores.activo("lab_L4")):
            r.headers["Content-Security-Policy"] = CSP
        return r

    @app.errorhandler(404)
    def no_encontrado(e):
        return render_template("error.html", codigo=404, mensaje=tr("Página no encontrada.")), 404

    @app.errorhandler(413)
    def demasiado_grande(e):
        return render_template("error.html", codigo=413, mensaje=tr("Petición demasiado grande.")), 413

    return app
