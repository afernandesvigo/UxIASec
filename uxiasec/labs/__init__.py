"""Registro de labs, en el orden de la clase."""
from .fase1 import L1, L2, L3, L4, L5

LABS = [L1(), L2(), L3(), L4(), L5()]

try:  # fase 2
    from .fase2 import LABS_FASE2
    LABS += LABS_FASE2
except ImportError:
    pass

try:  # fase 3 (ampliación)
    from .fase3 import LABS_FASE3
    LABS += LABS_FASE3
except ImportError:
    pass

POR_ID = {l.id: l for l in LABS}


def obtener(lab_id):
    return POR_ID.get(lab_id)
