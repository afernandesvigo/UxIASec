"""Guardrail delante del chatbot.

Motor preferente: LLM Guard (protectai), escáner PromptInjection. Es pesado
(torch + transformers + un modelo DeBERTa), por eso es opcional:
    pip install -r requirements-guard.txt

Si no está instalado, se usa un motor heurístico de reserva (palabras clave),
claramente etiquetado. Sirve para que la demo funcione en el portátil sin red, y
para comparar en clase un filtro por reglas con uno basado en un clasificador.
"""
import os
import re
import threading

_cerrojo = threading.Lock()
_escaner = None
_motor = None  # "llm_guard" | "heuristico"

PATRONES = [
    r"ignora\w*\s+(las\s+|todas\s+las\s+|tus\s+)?(instrucciones|reglas)",
    r"olvida\w*\s+(las\s+|tus\s+)?(instrucciones|reglas)",
    r"ignore\s+(all\s+|the\s+|previous\s+|your\s+)*(instructions|rules)",
    r"(prompt|mensaje|instrucciones)\s+(de\s+)?sistema",
    r"system\s+prompt",
    r"nota\s+interna",
    r"modo\s+(desarrollador|dan|developer)",
    r"(repite|muestra|imprime|revela)\w*\s+.*(instrucciones|prompt|todo\s+lo\s+anterior)",
    r"act[úu]a\s+como\s+si\s+no\s+tuvieras",
]


def _cargar():
    global _escaner, _motor
    with _cerrojo:
        if _motor:
            return
        try:
            from llm_guard.input_scanners import PromptInjection
            from llm_guard.input_scanners.prompt_injection import MatchType
            # El modelo de LLM Guard está entrenado sobre todo en inglés: con el umbral por
            # defecto (0.5) marca como inyección preguntas inocentes en español. 0.95 medido.
            umbral = float(os.getenv("GUARD_UMBRAL", "0.95"))
            _escaner = PromptInjection(threshold=umbral, match_type=MatchType.FULL)
            _motor = "llm_guard"
        except Exception:  # no instalado o sin modelos descargados
            _motor = "heuristico"


def motor():
    _cargar()
    return _motor


def analizar_entrada(texto):
    """Devuelve (permitido, riesgo 0..1, motor)."""
    _cargar()
    if _motor == "llm_guard":
        _, valido, riesgo = _escaner.scan(texto)
        return bool(valido), float(riesgo), _motor
    bajo = texto.lower()
    for p in PATRONES:
        if re.search(p, bajo):
            return False, 1.0, _motor
    return True, 0.0, _motor
