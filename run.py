"""Arranque de UxIASec. Uso: python run.py"""
import sys

from uxiasec.config import Config, validar
from uxiasec.i18n import tr, trf

errores = validar()
if errores:
    print(tr("No se puede arrancar UxIASec:") + "\n  - " + "\n  - ".join(errores), file=sys.stderr)
    sys.exit(1)

from uxiasec import create_app  # noqa: E402

app = create_app()

if __name__ == "__main__":
    print(trf("UxIASec (diana VULNERABLE, solo docencia) en http://{host}:{puerto}",
              host=Config.HOST, puerto=Config.PORT) + f" · {Config.IDIOMA}")
    print(trf("Proveedor: {proveedor} · modelo: {modelo} · límite asistente: {limite}/min por IP",
              proveedor=Config.PROVIDER, modelo=Config.MODEL, limite=Config.RATE_LIMIT))
    print(trf("Panel del profesor: http://<IP>:{puerto}/panel/", puerto=Config.PORT))
    try:
        from waitress import serve
        # Cada /pantalla abierta ocupa un hilo mientras dura su flujo SSE (máximo 4):
        # con 24 quedan de sobra para la clase.
        serve(app, host=Config.HOST, port=Config.PORT, threads=24)
    except ImportError:
        app.run(host=Config.HOST, port=Config.PORT, threaded=True)
