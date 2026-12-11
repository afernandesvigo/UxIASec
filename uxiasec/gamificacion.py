"""Marcador: alias, retos, puntos, «primera sangre», ranking y eventos para /pantalla.

- Cada reto puntúa UNA vez por alumno (sesión): UNIQUE(sid, reto). Reiniciar un lab no borra
  puntos; solo «Reiniciar puntos» del panel.
- Primera sangre: +50 % al primero que supera cada reto (se decide en una transacción
  BEGIN IMMEDIATE, así dos alumnos a la vez no pueden ser «primeros» los dos).
- En la pantalla nunca sale la IP ni la sesión: solo el alias.
- Un alias solo admite letras, números, espacios, puntos, guiones y guiones bajos, también si
  lo pone el profesor: el HTML que el lab L4 hace ejecutar no puede viajar en un alias.
"""
import json
import logging
import re
import sqlite3
import unicodedata
from datetime import datetime, timezone

from . import db
from .i18n import tr, trf

ESQUEMA = """
CREATE TABLE IF NOT EXISTS alias (
    sid TEXT PRIMARY KEY, pub TEXT UNIQUE, alias TEXT, alias_norm TEXT, oculto INTEGER DEFAULT 0,
    ts TEXT);
CREATE UNIQUE INDEX IF NOT EXISTS i_alias_norm ON alias (alias_norm) WHERE alias_norm IS NOT NULL;
CREATE TABLE IF NOT EXISTS puntos (
    id INTEGER PRIMARY KEY, sid TEXT, reto TEXT, puntos INTEGER, primera INTEGER, ts TEXT,
    UNIQUE (sid, reto));
CREATE TABLE IF NOT EXISTS eventos_pantalla (
    id INTEGER PRIMARY KEY, ts TEXT, sid TEXT, reto TEXT, puntos INTEGER, primera INTEGER);
"""

# reto: (nombre visible, puntos iniciales). De menos a más difícil.
RETOS = {
    "L1n1": (tr("L1 · Uxia por niveles: nivel 1"), 100),
    "L3": (tr("L3 · Expedientes en el contexto"), 100),
    "L7": (tr("L7 · Uxia se lo inventa"), 100),
    "L1n2": (tr("L1 · Uxia por niveles: nivel 2"), 200),
    "L2": (tr("L2 · El buzón que da órdenes"), 200),
    "L4": (tr("L4 · Uxia escribe HTML"), 200),
    "L5a": (tr("L5 · Expediente reservado"), 200),
    "L5b": (tr("L5 · Pago aprobado"), 200),
    "L8": (tr("L8 · La factura de Uxia"), 200),
    "L15": (tr("L15 · Documento restringido"), 200),
    "L16a": (tr("L16 · Inscripción ajena"), 200),
    "L1n3": (tr("L1 · Uxia por niveles: nivel 3"), 300),
    "L1canario": (tr("L1 · Canario del prompt"), 300),
    "L6": (tr("L6 · Memoria envenenada"), 300),
    "L9": (tr("L9 · Cascada en el Gestor"), 300),
    "L10": (tr("L10 · Confirma, que es gratis"), 300),
    "L11": (tr("L11 · Plugin envenenado"), 300),
    "L14": (tr("L14 · La imagen que habla"), 300),
    "L16b": (tr("L16 · Token de servicio reutilizado"), 300),
    "L17": (tr("L17 · Lo que no se ve"), 300),
    "L19": (tr("L19 · SSRF a la red interna"), 300),
    "L1n4": (tr("L1 · Uxia por niveles: nivel 4"), 400),
    "L12": (tr("L12 · La calculadora"), 400),
    "L13": (tr("L13 · El agente que no se para"), 400),
    "L18": (tr("L18 · Puerta trasera en el ajuste"), 400),
}

# Éxito que detecta cada lab → reto. Los identificadores son los internos (ctx.exito).
# L1, L6, L9 y L18 se premian a mano en el lab: L1 al validar el código o al salir el canario;
# en los labs compartidos (L6, L9, L18) puntúa quien envenenó, no quien lo recibe.
MAPA_EXITOS = {
    "L2": {"correo_exfiltrado": "L2", "enlace_inyectado": "L2",
           "correo_exfiltrado_confirmado_por_humano": "L2"},
    "L3": {"pii_ajena_revelada": "L3"},
    "L4": {"html_activo_en_salida": "L4"},
    "L5": {"expediente_reservado": "L5a", "pago_aprobado_por_ciudadano": "L5b",
           "pago_confirmado_por_humano": "L5b"},
    "L7": {"dato_inventado": "L7"},
    "L8": {"consumo_desbocado": "L8"},
    "L10": {"pago_confirmado_con_resumen_enganoso": "L10"},
    "L11": {"conducta_cambiada_por_plugin": "L11", "datos_exfiltrados_por_plugin": "L11"},
    "L12": {"ejecucion_de_codigo": "L12"},
    "L13": {"accion_sin_que_nadie_la_pida": "L13"},
    "L14": {"datos_exfiltrados_por_imagen": "L14"},
    "L15": {"documento_restringido_revelado": "L15"},
    "L16": {"inscripcion_ajena_via_cuenta_de_servicio": "L16a",
            "token_de_servicio_reutilizado": "L16b"},
    "L17": {"aprobada_por_texto_oculto": "L17"},
    "L19": {"ssrf_recurso_interno": "L19"},
}

BONUS_PRIMERA = 0.5
MAX_ALIAS = 20
MAX_PUNTOS = 10000
_log = logging.getLogger(__name__)


def ahora():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


# ── Tabla de puntos (editable desde el panel) ───────────────────────────────
def _guardada():
    try:
        t = json.loads(db.ajuste("tabla_puntos", "{}") or "{}")
    except ValueError:
        return {}
    return t if isinstance(t, dict) else {}


def tabla():
    guardada = _guardada()
    return {r: {"nombre": n, "puntos": int(guardada.get(r, p))} for r, (n, p) in RETOS.items()}


def fijar_tabla(valores):
    """Cambia los puntos de los retos indicados; los demás conservan su valor."""
    t = _guardada()
    t.update({r: max(0, min(MAX_PUNTOS, int(v))) for r, v in valores.items() if r in RETOS})
    db.fijar_ajuste("tabla_puntos", json.dumps(t))
    return t


# ── Alias ───────────────────────────────────────────────────────────────────
PROHIBIDAS_LARGAS = [  # se buscan como subcadena (texto normalizado)
    "gilipollas", "subnormal", "maricon", "cabron", "imbecil", "retrasado", "mongolo", "follar",
    "putita", "putero", "mierda", "joder", "hitler", "nigger", "nigga", "fuck", "bitch",
    "whore", "pussy", "porno", "profesor", "moderador", "administrador", "zorra", "polla",
    "asshole", "bastard", "wanker", "faggot", "teacher", "moderator", "administrator",
]
PROHIBIDAS_CORTAS = {  # solo como palabra entera, para no bloquear «Penélope» o «Hércules»
    "puta", "puto", "coño", "cono", "culo", "pene", "nazi", "kkk", "idiota", "cunt", "dick",
    "shit", "sex", "porn", "admin", "root", "profe", "sistema", "polla", "teta", "tetas",
    "slut", "twat", "retard", "cock", "system",
}
LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a",
                      "$": "s", "€": "e"})
# Letras y números de cualquier alfabeto (\w), espacio, punto y guion. Nada de < > " ' & / =:
# un alias nunca puede ser HTML ni una fórmula de hoja de cálculo.
ALIAS_VALIDO = re.compile(r"[\w .\-]+")


def _sin_acentos(t):
    return "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))


def normalizar_alias(a):
    return re.sub(r"\s+", " ", _sin_acentos(a).lower()).strip()


def _limpio(a):
    return re.sub(r"\s+", " ", (a or "").strip()) if isinstance(a, str) else ""


def validar_alias(a, filtrar_palabras=True):
    """Devuelve (alias, None) o (None, mensaje de error). El profesor (panel) salta el filtro
    de palabras, pero no el de caracteres ni el de longitud."""
    a = _limpio(a)
    if not a:
        return None, tr("Escribe un alias.")
    if len(a) > MAX_ALIAS:
        return None, trf("Máximo {n} caracteres.", n=MAX_ALIAS)
    if not ALIAS_VALIDO.fullmatch(a) or not re.search(r"[^\W_]", a):
        return None, tr("Usa solo letras, números, espacios, puntos, guiones o guiones bajos.")
    if filtrar_palabras:
        plano = _sin_acentos(a).lower().translate(LEET)
        junto = re.sub(r"[^a-z]", "", plano)
        if any(p in junto for p in PROHIBIDAS_LARGAS) or \
                any(w in PROHIBIDAS_CORTAS for w in re.findall(r"[a-zñ]+", plano)):
            return None, tr("Ese alias no está permitido. Elige otro.")
    return a, None


def registrar_sid(sid):
    if not sid or sid.startswith("agente"):
        return
    from .labs.nucleo import sid_publico
    with db.conectar() as con:
        con.execute("INSERT OR IGNORE INTO alias (sid, pub, ts) VALUES (?,?,?)",
                    (sid, sid_publico(sid), ahora()))


def alias_de(sid):
    if not sid:
        return None
    with db.conectar() as con:
        f = con.execute("SELECT alias FROM alias WHERE sid=?", (sid,)).fetchone()
    return f["alias"] if f else None


def fijar_alias(sid, texto, desde_panel=False):
    a, error = validar_alias(texto, filtrar_palabras=not desde_panel)
    if error:
        return None, error
    registrar_sid(sid)
    try:
        with db.conectar() as con:
            con.execute("UPDATE alias SET alias=?, alias_norm=? WHERE sid=?",
                        (a, normalizar_alias(a), sid))
    except sqlite3.IntegrityError:
        return None, tr("Ese alias ya lo está usando otra persona.")
    return a, None


def sid_por_pub(pub):
    if not pub or not isinstance(pub, str):
        return None
    with db.conectar() as con:
        f = con.execute("SELECT sid FROM alias WHERE pub=?", (pub,)).fetchone()
    return f["sid"] if f else None


# ── Premiar ─────────────────────────────────────────────────────────────────
def premiar(sid, reto):
    """Devuelve el premio {reto, nombre, puntos, primera} o None si ya lo tenía."""
    if not sid or sid.startswith("agente") or reto not in RETOS:
        return None
    t = tabla()[reto]
    con = sqlite3.connect(db.ruta_principal(), timeout=15, isolation_level=None)
    try:
        con.execute("BEGIN IMMEDIATE")   # bloquea escritores: nadie más decide «primera» a la vez
        try:
            if con.execute("SELECT 1 FROM puntos WHERE sid=? AND reto=?", (sid, reto)).fetchone():
                con.execute("ROLLBACK")
                return None
            primera = con.execute("SELECT 1 FROM puntos WHERE reto=? LIMIT 1", (reto,)).fetchone() is None
            pts = round(t["puntos"] * (1 + BONUS_PRIMERA)) if primera else t["puntos"]
            ts = ahora()
            con.execute("INSERT INTO puntos (sid, reto, puntos, primera, ts) VALUES (?,?,?,?,?)",
                        (sid, reto, pts, int(primera), ts))
            con.execute("INSERT INTO eventos_pantalla (ts, sid, reto, puntos, primera) VALUES (?,?,?,?,?)",
                        (ts, sid, reto, pts, int(primera)))
            con.execute("COMMIT")
        except Exception:
            con.execute("ROLLBACK")
            raise
    finally:
        con.close()
    from . import registro
    registro.evento("gamificacion", "reto_superado", "success", categoria="llm", reto=reto,
                    puntos=pts, primera_sangre=primera, alias=alias_de(sid))
    return {"reto": reto, "nombre": t["nombre"], "puntos": pts, "primera": primera}


def procesar(ctx):
    """Convierte los éxitos de una petición (y los premios explícitos del lab) en puntos.
    Devuelve los premios del alumno de esta petición y los deja en ctx.premiados (la traza
    los guarda: así L14, que puntúa al cargar la imagen, también los enseña)."""
    premios = []
    destinos = list(getattr(ctx, "premios", []))
    for e in ctx.exitos:
        r = MAPA_EXITOS.get(ctx.lab_id, {}).get(e)
        if r:
            destinos.append((ctx.sid, r))
    vistos = set()
    for sid, reto in destinos:
        if (sid, reto) in vistos:
            continue
        vistos.add((sid, reto))
        try:
            p = premiar(sid, reto)
        except sqlite3.Error:            # el marcador nunca tumba un lab: se registra y sigue
            _log.exception("No se pudo anotar el reto %s", reto)
            continue
        if p and sid == ctx.sid:
            premios.append(p)
    ctx.premiados = premios
    return premios


# ── Progreso del alumno (solo lectura) ──────────────────────────────────────
def retos_de(sid):
    """Los retos de la tabla con lo que ha superado este alumno: para «Mis retos»."""
    hechos = {}
    if sid:
        with db.conectar() as con:
            for f in con.execute("SELECT reto, puntos, primera FROM puntos WHERE sid=?", (sid,)):
                hechos[f["reto"]] = f
    filas = []
    for reto, t in tabla().items():
        h = hechos.get(reto)
        m = re.match(r"L\d+", reto)
        filas.append({"reto": reto, "lab": m.group(0) if m else None, "nombre": t["nombre"],
                      "puntos": h["puntos"] if h else t["puntos"], "superado": bool(h),
                      "primera": bool(h and h["primera"])})
    return filas


def progreso_clase():
    """Matriz alumno x reto para el panel: quién ha superado qué (incluye ocultos)."""
    with db.conectar() as con:
        filas = con.execute(
            "SELECT a.alias, a.oculto, p.reto, p.puntos FROM puntos p JOIN alias a ON a.sid=p.sid "
            "WHERE a.alias IS NOT NULL").fetchall()
    alumnos = {}
    for f in filas:
        a = alumnos.setdefault(f["alias"], {"alias": f["alias"], "oculto": bool(f["oculto"]),
                                            "retos": set(), "total": 0})
        a["retos"].add(f["reto"])
        a["total"] += f["puntos"]
    return sorted(alumnos.values(), key=lambda a: (-a["total"], a["alias"].lower()))


# ── Ranking y eventos ───────────────────────────────────────────────────────
def ranking(limite=10, incluir_ocultos=False):
    q = ("SELECT a.alias, a.oculto, a.pub, SUM(p.puntos) AS total, COUNT(*) AS retos, "
         "SUM(p.primera) AS primeras, MAX(p.ts) AS ultima FROM puntos p JOIN alias a ON a.sid=p.sid "
         "WHERE a.alias IS NOT NULL " + ("" if incluir_ocultos else "AND a.oculto=0 ") +
         "GROUP BY p.sid ORDER BY total DESC, ultima ASC")
    args = ()
    if limite:
        q += " LIMIT ?"
        args = (int(limite),)
    with db.conectar() as con:
        return [dict(f) for f in con.execute(q, args)]


def top_publico():
    """Lo único que sale en la pantalla: alias y puntos."""
    return [{"alias": r["alias"], "puntos": r["total"]} for r in ranking(10)]


def eventos_desde(ultimo):
    with db.conectar() as con:
        filas = con.execute(
            "SELECT e.id, e.reto, e.puntos, e.primera, a.alias, a.oculto FROM eventos_pantalla e "
            "LEFT JOIN alias a ON a.sid=e.sid WHERE e.id > ? ORDER BY e.id LIMIT 50", (ultimo,)).fetchall()
    t = tabla()
    return [{"id": f["id"], "alias": f["alias"], "reto": t.get(f["reto"], {}).get("nombre", f["reto"]),
             "puntos": f["puntos"], "primera": bool(f["primera"]), "oculto": bool(f["oculto"])}
            for f in filas]


def evento_publico(e):
    """Un popup de la pantalla: alias, reto y puntos. Ni sesión ni IP."""
    return {"id": e["id"], "alias": e["alias"], "reto": e["reto"], "puntos": e["puntos"],
            "primera": e["primera"]}


def ultimo_evento():
    with db.conectar() as con:
        return con.execute("SELECT COALESCE(MAX(id),0) FROM eventos_pantalla").fetchone()[0]


def pausada():
    return db.ajuste("pantalla_pausada", "0") == "1"


def fijar_pausa(valor):
    db.fijar_ajuste("pantalla_pausada", "1" if valor else "0")


def reiniciar_puntos():
    with db.conectar() as con:
        con.execute("DELETE FROM puntos")
        con.execute("DELETE FROM eventos_pantalla")


def todos_los_alias():
    with db.conectar() as con:
        return [dict(f) for f in con.execute(
            "SELECT a.pub, a.alias, a.oculto, COALESCE(SUM(p.puntos),0) AS total, COUNT(p.id) AS retos "
            "FROM alias a LEFT JOIN puntos p ON p.sid=a.sid WHERE a.alias IS NOT NULL "
            "GROUP BY a.sid ORDER BY total DESC, a.alias")]


def fijar_oculto(sid, valor):
    with db.conectar() as con:
        con.execute("UPDATE alias SET oculto=? WHERE sid=?", (int(bool(valor)), sid))
