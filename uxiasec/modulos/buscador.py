"""Buscador de notas de prensa. Fallo A03 (inyección SQL), con modo seguro.

Vulnerable: la consulta se monta concatenando el texto del usuario, sobre la BD
principal (donde también están los usuarios y los borradores), y se muestra el
error de SQL.
Seguro: consulta parametrizada sobre publico.db, abierta en solo lectura y sin la
tabla de usuarios (mínimo privilegio), y error genérico.
"""
import sqlite3

from flask import Blueprint, render_template, request

from .. import db, interruptores, registro

bp = Blueprint("buscador", __name__)


@bp.route("/prensa")
def prensa():
    seguro = interruptores.activo("sqli")
    q = request.args.get("q", "")[:500]
    resultados, error, sql = [], None, None

    try:
        if seguro:
            with db.conectar_publica_solo_lectura() as con:
                resultados = con.execute(
                    "SELECT titulo, fecha, resumen FROM notas WHERE titulo LIKE ? "
                    "ORDER BY fecha DESC", (f"%{q}%",)).fetchall()
        else:
            # VULNERABLE A PROPÓSITO: no copiar este patrón.
            sql = ("SELECT titulo, fecha, resumen FROM notas WHERE publicada = 1 "
                   f"AND titulo LIKE '%{q}%' ORDER BY fecha DESC")
            with db.conectar() as con:
                resultados = con.execute(sql).fetchall()
    except sqlite3.Error as e:
        error = "No se pudo completar la búsqueda." if seguro else f"Error de SQL: {e}"

    if q:
        registro.evento("buscador", "busqueda", "failure" if error else "success",
                        payload=q, modo_seguro=seguro, resultados=len(resultados),
                        error_sql=bool(error))
    return render_template("prensa.html", seguro=seguro, q=q, resultados=resultados,
                           error=error, sql=sql)
