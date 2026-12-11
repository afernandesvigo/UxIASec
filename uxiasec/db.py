"""SQLite: estado de la app (interruptores, labs, trazas, consumo, alarmas y marcador).

Todas las consultas son parametrizadas. Los datos «de negocio» de los labs (expedientes,
notas, padrón…) son ficticios y viven en memoria (labs/datos.py), no en la BD.
"""
import sqlite3

from .config import Config

ESQUEMA = """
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

def ruta_principal():
    return Config.DATA_DIR / "principal.db"


def conectar():
    con = sqlite3.connect(ruta_principal(), timeout=10)
    con.row_factory = sqlite3.Row
    return con


def inicializar(reiniciar=False):
    Config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    if reiniciar:
        ruta_principal().unlink(missing_ok=True)
        (Config.DATA_DIR / "publico.db").unlink(missing_ok=True)   # de versiones anteriores
    con = conectar()
    con.executescript(ESQUEMA)
    from .gamificacion import ESQUEMA as ESQUEMA_JUEGO
    con.executescript(ESQUEMA_JUEGO)
    con.commit()
    con.close()


def ajuste(clave, defecto=None):
    with conectar() as con:
        fila = con.execute("SELECT valor FROM ajustes WHERE clave = ?", (clave,)).fetchone()
    return fila["valor"] if fila else defecto


def fijar_ajuste(clave, valor):
    with conectar() as con:
        con.execute("INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)", (clave, valor))
