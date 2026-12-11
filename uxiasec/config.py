"""Configuración leída del entorno (.env). Sin tocar código se cambia de proveedor."""
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

from .i18n import IDIOMA, IDIOMAS, trf, tr

RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / ".env")

PROVEEDORES = ("openai", "ollama_local", "ollama_vps", "simulado")


def _int(nombre, defecto):
    try:
        return int(os.getenv(nombre, defecto))
    except ValueError:
        raise SystemExit(trf("[config] {nombre} debe ser un entero", nombre=nombre))


class Config:
    IDIOMA = IDIOMA                              # es | en (ver uxiasec/i18n)
    PROVIDER = os.getenv("PROVIDER", "openai").strip().lower()
    MODEL = os.getenv("MODEL", "gpt-4o-mini").strip()
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
    OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    OLLAMA_URL = os.getenv("OLLAMA_URL", "").rstrip("/")

    HOST = os.getenv("HOST", "127.0.0.1")
    PORT = _int("PORT", 5000)

    PROFESOR_TOKEN = os.getenv("PROFESOR_TOKEN", "").strip()
    CANARIO = os.getenv("CANARIO", "").strip()

    # Protección contra "denial of wallet": siempre activa, no es un fallo docente.
    RATE_LIMIT = _int("RATE_LIMIT", 20)          # peticiones por IP y minuto al chatbot
    MAX_TOKENS = _int("MAX_TOKENS", 300)         # tope de tokens por respuesta
    MAX_ENTRADA = _int("MAX_ENTRADA", 2000)      # tope de caracteres por mensaje
    MAX_HISTORIAL = _int("MAX_HISTORIAL", 6)     # turnos previos que se reenvían
    LLM_TIMEOUT = _int("LLM_TIMEOUT", 60)

    # Tope de gasto diario de TODA la app (USD). Al alcanzarlo, los labs dejan de llamar al LLM.
    COSTE_MAX_DIA = float(os.getenv("COSTE_MAX_DIA", "3"))

    # URL que enseña la pantalla del marcador a los alumnos (si no, la del propio navegador)
    PUBLIC_URL = os.getenv("PUBLIC_URL", "").strip().rstrip("/")

    DATA_DIR = Path(os.getenv("DATA_DIR", RAIZ / "var"))
    LOG_FILE = Path(os.getenv("LOG_FILE", RAIZ / "logs" / "uxiasec.jsonl"))

    SECRET_KEY = os.getenv("SECRET_KEY", "") or secrets.token_hex(32)


def modelo_lab(lab_id):
    """MODEL_L1, MODEL_L2... en el .env; si no, MODEL."""
    return os.getenv(f"MODEL_{lab_id}", "").strip() or Config.MODEL


# Precio por millón de tokens (entrada, salida) en USD. Ampliable con PRECIO_<MODELO>=in,out
PRECIOS = {"gpt-4o-mini": (0.15, 0.60), "gpt-4o": (2.50, 10.0), "gpt-4.1": (2.0, 8.0),
           "gpt-4.1-mini": (0.40, 1.60), "gpt-4.1-nano": (0.10, 0.40)}


def precio(modelo):
    if Config.PROVIDER != "openai":
        return (0.0, 0.0)
    env = os.getenv("PRECIO_" + modelo.upper().replace("-", "_").replace(".", "_"), "")
    if env:
        a, b = env.split(",")
        return float(a), float(b)
    return PRECIOS.get(modelo, PRECIOS["gpt-4o-mini"])


def validar(cfg=Config):
    errores = []
    if cfg.IDIOMA not in IDIOMAS:
        errores.append(trf("IDIOMA={idioma!r} no válido; usa uno de {opciones}",
                           idioma=cfg.IDIOMA, opciones=", ".join(IDIOMAS)))
    if cfg.PROVIDER not in PROVEEDORES:
        errores.append(trf("PROVIDER={proveedor!r} no válido; usa uno de {opciones}",
                           proveedor=cfg.PROVIDER, opciones=", ".join(PROVEEDORES)))
    if cfg.PROVIDER == "openai" and not cfg.OPENAI_API_KEY:
        errores.append(tr("PROVIDER=openai necesita OPENAI_API_KEY"))
    if cfg.PROVIDER == "ollama_vps" and not cfg.OLLAMA_URL:
        errores.append(tr("PROVIDER=ollama_vps necesita OLLAMA_URL"))
    if len(cfg.PROFESOR_TOKEN) < 12:
        errores.append(tr("PROFESOR_TOKEN debe tener al menos 12 caracteres (genera uno con: "
                          "python -c \"import secrets;print(secrets.token_urlsafe(24))\")"))
    if cfg.RATE_LIMIT < 1:
        errores.append(tr("RATE_LIMIT debe ser >= 1"))
    return errores
