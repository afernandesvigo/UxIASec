#!/usr/bin/env python3
"""Instalador de UxIASec (Linux, macOS y Windows).

    python instalar.py                      # interactivo
    python instalar.py --proveedor simulado --sin-preguntas
    python instalar.py --proveedor openai --clave sk-... --sin-preguntas
    python instalar.py --docker             # solo prepara .env para docker compose
    python instalar.py --idioma en          # instancia en inglés (English instance)

Crea el entorno virtual .venv, instala dependencias y genera un .env con un token de
profesor y una clave de sesión aleatorios. No toca un .env existente salvo con --forzar.
"""
import argparse
import os
import secrets
import shutil
import subprocess
import sys
import venv
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
WIN = os.name == "nt"
PY_VENV = RAIZ / ".venv" / ("Scripts/python.exe" if WIN else "bin/python")
IDIOMA = "es"


def t(es, en):
    """Mensajes del instalador en el idioma elegido (aún no hay .venv para usar uxiasec.i18n)."""
    return en if IDIOMA == "en" else es


def preguntar(texto, defecto, opciones=None, interactivo=True):
    if not interactivo:
        return defecto
    sufijo = f" [{'/'.join(opciones)}]" if opciones else ""
    while True:
        r = input(f"{texto}{sufijo} ({t('por defecto', 'default')}: {defecto or t('vacío', 'empty')}): "
                  ).strip() or defecto
        if not opciones or r in opciones:
            return r
        print(t("  Opción no válida. Elige una de: ", "  Invalid option. Choose one of: ") + ", ".join(opciones))


def escribir_env(valores, forzar):
    destino = RAIZ / ".env"
    if destino.exists() and not forzar:
        print(t(f"· Ya existe {destino.name}: no lo toco (usa --forzar para regenerarlo).",
                f"· {destino.name} already exists: leaving it alone (use --forzar to regenerate it)."))
        return False
    lineas = []
    for linea in (RAIZ / ".env.example").read_text(encoding="utf-8").splitlines():
        clave = linea.split("=", 1)[0] if "=" in linea and not linea.startswith("#") else None
        lineas.append(f"{clave}={valores[clave]}" if clave in valores else linea)
    destino.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    if not WIN:
        destino.chmod(0o600)
    print(t(f"· {destino.name} creado.", f"· {destino.name} created."))
    return True


def main():
    ap = argparse.ArgumentParser(description="Instala UxIASec")
    ap.add_argument("--proveedor", choices=["openai", "ollama_local", "ollama_vps", "simulado"])
    ap.add_argument("--modelo")
    ap.add_argument("--clave", help="OPENAI_API_KEY (usa una clave dedicada con tope de gasto)")
    ap.add_argument("--ollama-url", default="")
    ap.add_argument("--host", help="127.0.0.1 (solo este equipo) o 0.0.0.0 (alumnos por la red)")
    ap.add_argument("--puerto", default="5000")
    ap.add_argument("--docker", action="store_true", help="solo generar .env para docker compose")
    ap.add_argument("--con-guard", action="store_true", help="instalar también LLM Guard (~3,5 GB)")
    ap.add_argument("--sin-preguntas", action="store_true")
    ap.add_argument("--forzar", action="store_true", help="regenerar .env aunque exista")
    ap.add_argument("--idioma", choices=["es", "en"], help="idioma de la instancia / instance language")
    a = ap.parse_args()
    inter = not a.sin_preguntas and sys.stdin.isatty()
    global IDIOMA
    IDIOMA = a.idioma or preguntar("Idioma de la instancia / Instance language", "es", ["es", "en"], inter)

    if sys.version_info < (3, 10):
        sys.exit(t("UxIASec necesita Python 3.10 o superior.", "UxIASec needs Python 3.10 or later."))

    print(t("UxIASec · diana DELIBERADAMENTE VULNERABLE para docencia. Úsala en un entorno controlado.\n",
            "UxIASec · DELIBERATELY VULNERABLE target for teaching. Use it in a controlled environment.\n"))

    prov = a.proveedor or preguntar(t("Proveedor de LLM", "LLM provider"), "simulado",
                                    ["openai", "ollama_local", "ollama_vps", "simulado"], inter)
    modelo = a.modelo or preguntar(t("Modelo", "Model"), "gpt-4o-mini" if prov == "openai" else
                                   ("llama3.2:3b" if prov.startswith("ollama") else "gpt-4o-mini"),
                                   interactivo=inter)
    clave = a.clave or ""
    if prov == "openai" and not clave:
        clave = preguntar(t("OPENAI_API_KEY (clave DEDICADA con tope de gasto bajo)",
                            "OPENAI_API_KEY (DEDICATED key with a low spending cap)"), "", interactivo=inter)
        if not clave:
            sys.exit(t("Con PROVIDER=openai hace falta una clave (--clave). O usa --proveedor simulado.",
                       "PROVIDER=openai needs a key (--clave). Or use --proveedor simulado."))
    ollama = a.ollama_url
    if prov == "ollama_vps" and not ollama:
        ollama = preguntar("OLLAMA_URL", "http://127.0.0.1:11434", interactivo=inter)
    host = a.host or preguntar(t("¿Dónde escucha? 127.0.0.1 = solo este equipo, 0.0.0.0 = toda la red",
                                 "Where does it listen? 127.0.0.1 = this machine only, 0.0.0.0 = whole network"),
                               "127.0.0.1", ["127.0.0.1", "0.0.0.0"], inter)

    token = secrets.token_urlsafe(18)
    creado = escribir_env({
        "IDIOMA": IDIOMA, "PROVIDER": prov, "MODEL": modelo, "OPENAI_API_KEY": clave, "OLLAMA_URL": ollama,
        "HOST": host, "PORT": a.puerto, "PROFESOR_TOKEN": token,
        "SECRET_KEY": secrets.token_hex(32), "WITH_GUARD": "1" if a.con_guard else "0",
    }, a.forzar)
    for d in ("var", "logs"):
        (RAIZ / d).mkdir(exist_ok=True)

    if a.docker:
        print(t("\nListo para Docker:\n"
                "  sudo chown 10001 logs        # Linux: el contenedor escribe el log como uid 10001\n"
                "  docker compose up -d --build",
                "\nReady for Docker:\n"
                "  sudo chown 10001 logs        # Linux: the container writes the log as uid 10001\n"
                "  docker compose up -d --build"))
    else:
        if not PY_VENV.exists():
            print(t("· Creando entorno virtual .venv …", "· Creating virtual environment .venv …"))
            venv.create(RAIZ / ".venv", with_pip=True)
        print(t("· Instalando dependencias …", "· Installing dependencies …"))
        subprocess.check_call([str(PY_VENV), "-m", "pip", "install", "-q", "--upgrade", "pip"])
        subprocess.check_call([str(PY_VENV), "-m", "pip", "install", "-q", "-r",
                               str(RAIZ / "requirements.txt")])
        if a.con_guard:
            print(t("· Instalando LLM Guard (tarda) …", "· Installing LLM Guard (this takes a while) …"))
            subprocess.check_call([str(PY_VENV), "-m", "pip", "install", "-q", "-r",
                                   str(RAIZ / "requirements-guard.txt")])
        if prov == "ollama_local" and shutil.which("ollama"):
            print(t("· Recuerda descargar el modelo una vez: ", "· Remember to download the model once: ")
                  + f"ollama pull {modelo}")
        lanzar = r".venv\Scripts\python run.py" if WIN else ".venv/bin/python run.py"
        print(t("\nListo. Arranca con:\n  ", "\nDone. Start it with:\n  ") + lanzar)

    ip = "localhost" if host == "127.0.0.1" else t("<IP-de-este-equipo>", "<IP-of-this-machine>")
    print(f"\nWeb:   http://{ip}:{a.puerto}/labs")
    print(f"Panel: http://localhost:{a.puerto}/panel/")
    if creado:
        print(t(f"Token del panel del profesor: {token}   (también está en .env)",
                f"Teacher panel token: {token}   (also in .env)"))


if __name__ == "__main__":
    main()
