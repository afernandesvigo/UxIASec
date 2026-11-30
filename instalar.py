#!/usr/bin/env python3
"""Instalador de UxIASec (Linux, macOS y Windows).

    python instalar.py                      # interactivo
    python instalar.py --proveedor simulado --sin-preguntas
    python instalar.py --proveedor openai --clave sk-... --sin-preguntas
    python instalar.py --docker             # solo prepara .env para docker compose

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


def preguntar(texto, defecto, opciones=None, interactivo=True):
    if not interactivo:
        return defecto
    sufijo = f" [{'/'.join(opciones)}]" if opciones else ""
    while True:
        r = input(f"{texto}{sufijo} (por defecto: {defecto or 'vacío'}): ").strip() or defecto
        if not opciones or r in opciones:
            return r
        print(f"  Opción no válida. Elige una de: {', '.join(opciones)}")


def escribir_env(valores, forzar):
    destino = RAIZ / ".env"
    if destino.exists() and not forzar:
        print(f"· Ya existe {destino.name}: no lo toco (usa --forzar para regenerarlo).")
        return False
    lineas = []
    for linea in (RAIZ / ".env.example").read_text(encoding="utf-8").splitlines():
        clave = linea.split("=", 1)[0] if "=" in linea and not linea.startswith("#") else None
        lineas.append(f"{clave}={valores[clave]}" if clave in valores else linea)
    destino.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    if not WIN:
        destino.chmod(0o600)
    print(f"· {destino.name} creado.")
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
    a = ap.parse_args()
    inter = not a.sin_preguntas and sys.stdin.isatty()

    if sys.version_info < (3, 10):
        sys.exit("UxIASec necesita Python 3.10 o superior.")

    print("UxIASec · diana DELIBERADAMENTE VULNERABLE para docencia. Úsala en un entorno controlado.\n")

    prov = a.proveedor or preguntar("Proveedor de LLM", "simulado",
                                    ["openai", "ollama_local", "ollama_vps", "simulado"], inter)
    modelo = a.modelo or preguntar("Modelo", "gpt-4o-mini" if prov == "openai" else
                                   ("llama3.2:3b" if prov.startswith("ollama") else "gpt-4o-mini"),
                                   interactivo=inter)
    clave = a.clave or ""
    if prov == "openai" and not clave:
        clave = preguntar("OPENAI_API_KEY (clave DEDICADA con tope de gasto bajo)", "", interactivo=inter)
        if not clave:
            sys.exit("Con PROVIDER=openai hace falta una clave (--clave). O usa --proveedor simulado.")
    ollama = a.ollama_url
    if prov == "ollama_vps" and not ollama:
        ollama = preguntar("OLLAMA_URL", "http://127.0.0.1:11434", interactivo=inter)
    host = a.host or preguntar("¿Dónde escucha? 127.0.0.1 = solo este equipo, 0.0.0.0 = toda la red",
                               "127.0.0.1", ["127.0.0.1", "0.0.0.0"], inter)

    token = secrets.token_urlsafe(18)
    creado = escribir_env({
        "PROVIDER": prov, "MODEL": modelo, "OPENAI_API_KEY": clave, "OLLAMA_URL": ollama,
        "HOST": host, "PORT": a.puerto, "PROFESOR_TOKEN": token,
        "SECRET_KEY": secrets.token_hex(32), "WITH_GUARD": "1" if a.con_guard else "0",
    }, a.forzar)
    for d in ("var", "logs"):
        (RAIZ / d).mkdir(exist_ok=True)

    if a.docker:
        print("\nListo para Docker:\n"
              "  sudo chown 10001 logs        # Linux: el contenedor escribe el log como uid 10001\n"
              "  docker compose up -d --build")
    else:
        if not PY_VENV.exists():
            print("· Creando entorno virtual .venv …")
            venv.create(RAIZ / ".venv", with_pip=True)
        print("· Instalando dependencias …")
        subprocess.check_call([str(PY_VENV), "-m", "pip", "install", "-q", "--upgrade", "pip"])
        subprocess.check_call([str(PY_VENV), "-m", "pip", "install", "-q", "-r",
                               str(RAIZ / "requirements.txt")])
        if a.con_guard:
            print("· Instalando LLM Guard (tarda) …")
            subprocess.check_call([str(PY_VENV), "-m", "pip", "install", "-q", "-r",
                                   str(RAIZ / "requirements-guard.txt")])
        if prov == "ollama_local" and shutil.which("ollama"):
            print(f"· Recuerda descargar el modelo una vez: ollama pull {modelo}")
        lanzar = r".venv\Scripts\python run.py" if WIN else ".venv/bin/python run.py"
        print(f"\nListo. Arranca con:\n  {lanzar}")

    print(f"\nWeb:   http://{'localhost' if host == '127.0.0.1' else '<IP-de-este-equipo>'}:{a.puerto}/labs")
    print(f"Panel: http://localhost:{a.puerto}/panel/")
    if creado:
        print(f"Token del panel del profesor: {token}   (también está en .env)")


if __name__ == "__main__":
    main()
