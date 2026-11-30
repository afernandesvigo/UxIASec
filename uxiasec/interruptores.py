"""Un interruptor de "modo seguro" por cada fallo. Desactivado = vulnerable."""
from . import db

INTERRUPTORES = {
    "login": ("Acceso", "Hash fuerte, mensaje genérico, bloqueo por intentos y cookie endurecida."),
    "sqli": ("Buscador de prensa", "Consulta parametrizada sobre una BD pública de solo lectura (mínimo privilegio)."),
    "xss": ("Buzón ciudadano", "Salida escapada y cabecera Content-Security-Policy."),
    "guardrail": ("Asistente: guardrail (LLM01)", "Filtro de inyección de prompts delante del modelo."),
    "privilegio": ("Asistente: mínimo privilegio (LLM02)", "La nota interna con el secreto sale del prompt."),
    "canario": ("Asistente: bloqueo por canario (LLM07)", "Si la respuesta contiene el canario o un secreto conocido, no llega al usuario."),
}


LABS_IDS = [f"L{i}" for i in range(1, 14)]


def valido(clave):
    return clave in INTERRUPTORES or (clave.startswith("lab_") and clave[4:] in LABS_IDS)


def activo(clave):
    with db.conectar() as con:
        fila = con.execute("SELECT activo FROM interruptores WHERE clave = ?", (clave,)).fetchone()
    return bool(fila and fila["activo"])


def labs():
    with db.conectar() as con:
        estado = {f["clave"]: bool(f["activo"]) for f in con.execute(
            "SELECT clave, activo FROM interruptores WHERE clave LIKE 'lab_%'")}
    return {i: estado.get(f"lab_{i}", False) for i in LABS_IDS}


def todos():
    with db.conectar() as con:
        estado = {f["clave"]: bool(f["activo"])
                  for f in con.execute("SELECT clave, activo FROM interruptores")}
    return {k: estado.get(k, False) for k in INTERRUPTORES}


def fijar(clave, valor):
    if not valido(clave):
        raise KeyError(clave)
    with db.conectar() as con:
        con.execute("INSERT OR REPLACE INTO interruptores (clave, activo) VALUES (?, ?)",
                    (clave, int(bool(valor))))
