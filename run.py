"""Arranque de UxIASec. Uso: python run.py"""
import sys

from uxiasec.config import Config, validar

errores = validar()
if errores:
    print("No se puede arrancar UxIASec:\n  - " + "\n  - ".join(errores), file=sys.stderr)
    sys.exit(1)

from uxiasec import create_app  # noqa: E402

app = create_app()

if __name__ == "__main__":
    print(f"UxIASec (diana VULNERABLE, solo docencia) en http://{Config.HOST}:{Config.PORT}")
    print(f"Proveedor: {Config.PROVIDER} · modelo: {Config.MODEL} · "
          f"límite asistente: {Config.RATE_LIMIT}/min por IP")
    print(f"Panel del profesor: http://<IP>:{Config.PORT}/panel/")
    try:
        from waitress import serve
        serve(app, host=Config.HOST, port=Config.PORT, threads=8)
    except ImportError:
        app.run(host=Config.HOST, port=Config.PORT, threaded=True)
