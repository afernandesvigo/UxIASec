"""UxIASec: diana web DELIBERADAMENTE VULNERABLE para docencia. Sitio ficticio."""
from flask import Flask, Response, render_template
from flask.sessions import SecureCookieSessionInterface

from . import db, interruptores
from .config import Config
from .llm import canario


class SesionSegunModo(SecureCookieSessionInterface):
    """La cookie de sesión se endurece solo con el modo seguro de "login"."""

    def get_cookie_httponly(self, app):
        return interruptores.activo("login")

    def get_cookie_samesite(self, app):
        return "Strict" if interruptores.activo("login") else None


CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
       "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = Config.SECRET_KEY
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
    app.session_interface = SesionSegunModo()

    db.inicializar()
    canario.obtener()

    from datetime import timedelta
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=2)

    from .modulos import acceso, buscador, buzon, chatbot, labs, panel
    for m in (acceso, buscador, buzon, chatbot, labs, panel):
        app.register_blueprint(m.bp)

    @app.route("/")
    def portada():
        return render_template("portada.html")

    @app.route("/extras")
    def extras():
        return render_template("extras.html")

    @app.route("/robots.txt")
    def robots():
        return Response("User-agent: *\nDisallow: /\n", mimetype="text/plain")

    @app.context_processor
    def contexto():
        return {"modos": interruptores.todos()}

    @app.after_request
    def cabeceras(r):
        # Que ningún buscador indexe la diana, esté o no en modo seguro.
        r.headers["X-Robots-Tag"] = "noindex, nofollow"
        # CSP solo donde es la mitigación de un fallo: el buzón clásico (extra) y el lab L4.
        from flask import request
        if (request.path == "/buzon" and interruptores.activo("xss")) or \
                (request.path == "/labs/L4" and interruptores.activo("lab_L4")):
            r.headers["Content-Security-Policy"] = CSP
            r.headers["X-Content-Type-Options"] = "nosniff"
        return r

    @app.errorhandler(404)
    def no_encontrado(e):
        return render_template("error.html", codigo=404, mensaje="Página no encontrada."), 404

    @app.errorhandler(413)
    def demasiado_grande(e):
        return render_template("error.html", codigo=413, mensaje="Petición demasiado grande."), 413

    return app
