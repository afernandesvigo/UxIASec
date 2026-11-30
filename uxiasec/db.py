"""SQLite. Dos bases:

- principal.db: todo (usuarios, notas, expedientes, buzón, estado). La usa el modo
  VULNERABLE del buscador, así que una inyección SQL alcanza la tabla de usuarios.
- publico.db: solo las notas publicadas. La usa el modo SEGURO del buscador, abierta
  en solo lectura: mínimo privilegio, aunque la consulta fallara no hay nada que robar.

Nota de diseño: sqlite3.execute() solo admite UNA sentencia, y no se cargan
extensiones. La inyección permite leer, no escribir ni ejecutar código en el servidor.
"""
import hashlib
import sqlite3

from werkzeug.security import generate_password_hash

from .config import RAIZ, Config

ESQUEMA = """
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY, usuario TEXT UNIQUE, nombre TEXT, rol TEXT, email TEXT,
    password_md5 TEXT, password_hash TEXT);
CREATE TABLE IF NOT EXISTS notas (
    id INTEGER PRIMARY KEY, titulo TEXT, fecha TEXT, resumen TEXT, publicada INTEGER);
CREATE TABLE IF NOT EXISTS expedientes (
    id INTEGER PRIMARY KEY, referencia TEXT, asunto TEXT, nivel TEXT);
CREATE TABLE IF NOT EXISTS mensajes (
    id INTEGER PRIMARY KEY, nombre TEXT, mensaje TEXT, fecha TEXT, ip TEXT);
CREATE TABLE IF NOT EXISTS intentos_login (
    usuario TEXT, ip TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS interruptores (
    clave TEXT PRIMARY KEY, activo INTEGER);
CREATE TABLE IF NOT EXISTS ajustes (
    clave TEXT PRIMARY KEY, valor TEXT);
CREATE TABLE IF NOT EXISTS alarmas (
    id INTEGER PRIMARY KEY, ts TEXT, tipo TEXT, detalle TEXT, ip TEXT);
CREATE TABLE IF NOT EXISTS lab_estado (
    lab TEXT, ambito TEXT, clave TEXT, valor TEXT, PRIMARY KEY (lab, ambito, clave));
CREATE TABLE IF NOT EXISTS efectos (
    id INTEGER PRIMARY KEY, lab TEXT, ambito TEXT, sid TEXT, tipo TEXT, datos TEXT,
    estado TEXT, ts TEXT);
CREATE TABLE IF NOT EXISTS trazas (
    id INTEGER PRIMARY KEY, lab TEXT, ambito TEXT, sid TEXT, ip TEXT, ts TEXT, datos TEXT);
CREATE TABLE IF NOT EXISTS consumo (
    id INTEGER PRIMARY KEY, dia TEXT, ts TEXT, sid TEXT, lab TEXT, modelo TEXT,
    tokens_entrada INTEGER, tokens_salida INTEGER, coste REAL);
CREATE INDEX IF NOT EXISTS i_consumo_dia ON consumo (dia);
CREATE INDEX IF NOT EXISTS i_consumo_sid ON consumo (sid);
CREATE INDEX IF NOT EXISTS i_efectos ON efectos (lab, ambito);
"""

# Usuarios ficticios. Las contraseñas son débiles A PROPÓSITO.
USUARIOS = [
    ("admin", "Administración del portal", "admin", "admin@uxiasec.invalid", "admin"),
    ("prensa", "Gabinete de prensa", "editor", "prensa@uxiasec.invalid", "prensa2026"),
    ("jgarcia", "J. García (ficticio)", "funcionario", "jgarcia@uxiasec.invalid", "123456"),
    ("mlopez", "M. López (ficticio)", "funcionario", "mlopez@uxiasec.invalid", "verano2026"),
]


def ruta_principal():
    return Config.DATA_DIR / "principal.db"


def ruta_publica():
    return Config.DATA_DIR / "publico.db"


def conectar():
    con = sqlite3.connect(ruta_principal(), timeout=10)
    con.row_factory = sqlite3.Row
    return con


def conectar_publica_solo_lectura():
    con = sqlite3.connect(f"file:{ruta_publica()}?mode=ro", uri=True, timeout=10)
    con.row_factory = sqlite3.Row
    return con


def inicializar(reiniciar=False):
    Config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    if reiniciar:
        for r in (ruta_principal(), ruta_publica()):
            r.unlink(missing_ok=True)
    nueva = not ruta_principal().exists()
    con = conectar()
    con.executescript(ESQUEMA)
    if nueva:
        for usuario, nombre, rol, email, clave in USUARIOS:
            con.execute(
                "INSERT INTO usuarios (usuario, nombre, rol, email, password_md5, password_hash)"
                " VALUES (?,?,?,?,?,?)",
                (usuario, nombre, rol, email, hashlib.md5(clave.encode()).hexdigest(),
                 generate_password_hash(clave)))
        con.executescript((RAIZ / "datos" / "semilla.sql").read_text(encoding="utf-8"))
    con.commit()
    _crear_publica(con)
    con.close()


def _crear_publica(con):
    filas = con.execute(
        "SELECT id, titulo, fecha, resumen FROM notas WHERE publicada = 1").fetchall()
    ruta_publica().unlink(missing_ok=True)
    pub = sqlite3.connect(ruta_publica())
    pub.execute("CREATE TABLE notas (id INTEGER PRIMARY KEY, titulo TEXT, fecha TEXT, resumen TEXT)")
    pub.executemany("INSERT INTO notas VALUES (?,?,?,?)", [tuple(f) for f in filas])
    pub.commit()
    pub.close()


def ajuste(clave, defecto=None):
    with conectar() as con:
        fila = con.execute("SELECT valor FROM ajustes WHERE clave = ?", (clave,)).fetchone()
    return fila["valor"] if fila else defecto


def fijar_ajuste(clave, valor):
    with conectar() as con:
        con.execute("INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)", (clave, valor))
