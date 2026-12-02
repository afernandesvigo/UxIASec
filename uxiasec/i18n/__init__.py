"""Idioma de la instancia: IDIOMA=es|en en el .env (por defecto, es).

El idioma es POR INSTANCIA, no por alumno: los labs compartidos (L6, L9, L18) tienen estado
común a toda la clase, y las mediciones de cada lab (cae en 1-3 intentos, aguanta en modo
seguro) valen para un idioma. Una clase en inglés = una instancia con IDIOMA=en.

- tr("texto en español")     -> el texto en el idioma de la instancia.
- trf("… {x} …", x=valor)     -> igual, con .format().
- por_idioma(es=…, en=…)       -> para lo que no es texto: expresiones regulares, palabras
                                  vacías del buscador, respuestas esperadas de un oráculo…
- vista(obj)                   -> claves (y valores internos) de un JSON que va a ver el modelo.

El catálogo inglés (en.py) usa como clave la frase española EXACTA. Si alguien cambia un
texto en español y no actualiza en.py, la prueba tests/test_idioma.py falla.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent.parent / ".env")

IDIOMAS = ("es", "en")
IDIOMA = (os.getenv("IDIOMA", "es").strip().lower() or "es")

CATALOGO, CLAVES, VALORES, HERRAMIENTAS, PARAMETROS, EXITOS = {}, {}, {}, {}, {}, {}
if IDIOMA == "en":
    from .en import CATALOGO, CLAVES, EXITOS, HERRAMIENTAS, PARAMETROS, VALORES  # noqa: F811


def tr(texto):
    if IDIOMA == "es":
        return texto
    for tabla in (CATALOGO, VALORES, CLAVES, EXITOS):  # frases; valores internos («pendiente»…);
        if texto in tabla:                              # claves de datos («dni»…); ids de éxito/alarma
            return tabla[texto]
    return texto


def trf(plantilla, /, **kw):          # «/»: así un campo puede llamarse «texto» o «plantilla»
    return tr(plantilla).format(**kw)


def por_idioma(**valores):
    return valores[IDIOMA] if IDIOMA in valores else valores["es"]


def nombre_herramienta(interno):
    """Nombre con el que el MODELO ve una herramienta (en español, el interno)."""
    return HERRAMIENTAS.get(interno, interno)


def nombre_parametro(interno):
    return PARAMETROS.get(interno, interno)


_PARAMETROS_INVERSO = {v: k for k, v in PARAMETROS.items()}


def parametro_interno(mostrado):
    return _PARAMETROS_INVERSO.get(mostrado, mostrado)


def vista(o):
    """Traduce las claves de un dict/lista (y los valores internos como «pendiente» o
    «reservado») antes de enseñárselo al modelo. En español no cambia nada."""
    if IDIOMA == "es":
        return o
    if isinstance(o, dict):
        return {CLAVES.get(k, k): vista(v) for k, v in o.items()}
    if isinstance(o, list):
        return [vista(v) for v in o]
    if isinstance(o, str):
        return VALORES.get(o, o)
    return o


def catalogo_js():
    """Lo que necesita el navegador: las cadenas tr("…") de static/*.js más las claves y
    valores internos que el JS pinta (estado de un pago, tipo de paso de la traza…)."""
    if IDIOMA == "es":
        return {}
    import re
    estaticos = Path(__file__).resolve().parent.parent / "static"
    claves = set()
    for f in estaticos.glob("*.js"):
        claves |= set(re.findall(r'\btr\("((?:[^"\\]|\\.)*)"\)', f.read_text(encoding="utf-8")))
    out = {k: CATALOGO[k] for k in claves if k in CATALOGO}
    out.update(CLAVES)
    out.update(VALORES)
    out.update(EXITOS)
    return out
