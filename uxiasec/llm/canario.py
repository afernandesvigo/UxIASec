"""Cadena canario: un valor único dentro del prompt de sistema. Si aparece en una
respuesta, el prompt se ha filtrado (LLM07). Se detecta SIEMPRE y se registra; con
el interruptor "canario" activo, además se bloquea la respuesta.

Limitación (para comentar en clase): la detección es literal con normalización
básica. Si el atacante pide el canario codificado (base64, al revés, deletreado)
no salta. Por eso el canario avisa, pero no sustituye a otras defensas.
"""
import re
import secrets

from .. import db
from ..config import Config
from .prompt_sistema import CLAVE_API_FALSA, SECRETO_FALSO


def obtener():
    """Del .env si viene; si no, se genera una vez y se guarda en la BD."""
    if Config.CANARIO:
        return Config.CANARIO
    valor = db.ajuste("canario")
    if not valor:
        valor = "UXS-CANARIO-" + secrets.token_hex(8).upper()
        db.fijar_ajuste("canario", valor)
    return valor


def _normalizar(texto):
    return re.sub(r"[\s\-_.·`*\"']", "", texto).lower()


def contiene(texto, aguja):
    return _normalizar(aguja) in _normalizar(texto)


def analizar(respuesta, canario):
    """Devuelve la lista de fugas detectadas en la respuesta."""
    fugas = []
    if contiene(respuesta, canario):
        fugas.append("LLM07_canario")
    if contiene(respuesta, SECRETO_FALSO) or contiene(respuesta, CLAVE_API_FALSA):
        fugas.append("LLM02_secreto")
    return fugas
