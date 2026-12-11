"""El catálogo inglés está completo y la instancia inglesa no enseña español.

Estas pruebas corren sea cual sea el IDIOMA del proceso: leen el código fuente y el módulo
uxiasec.i18n.en directamente, y la instancia inglesa la arrancan en un subproceso.
"""
import ast
import functools
import json
import os
import re
import string
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from uxiasec.i18n import en  # noqa: E402

PATRON_TR = re.compile(r'\btr\("((?:[^"\\]|\\.)*)"\)')


def _py():
    return [f for f in (RAIZ / "uxiasec").rglob("*.py") if "i18n" not in f.parts] + [RAIZ / "run.py"]


def _llamadas(f, nombres=("tr", "trf")):
    for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in nombres and n.args:
            yield n


def claves_del_codigo():
    """{frase: {"py", "html", "js"}} con todas las frases que pasan por tr()/trf()."""
    out = {}
    for f in _py():
        for n in _llamadas(f):
            a = n.args[0]
            if isinstance(a, ast.Constant) and isinstance(a.value, str):
                out.setdefault(a.value, set()).add("py")
    for f in (RAIZ / "uxiasec" / "templates").glob("*.html"):
        for m in PATRON_TR.finditer(f.read_text(encoding="utf-8")):
            out.setdefault(m.group(1), set()).add("html")
    for f in (RAIZ / "uxiasec" / "static").glob("*.js"):
        for m in PATRON_TR.finditer(f.read_text(encoding="utf-8")):
            out.setdefault(json.loads('"' + m.group(1) + '"'), set()).add("js")
    return out


def test_todo_texto_marcado_tiene_traduccion():
    faltan = sorted(k for k in claves_del_codigo() if k not in en.CATALOGO)
    assert not faltan, f"{len(faltan)} frases sin traducir en uxiasec/i18n/en.py:\n" + "\n".join(faltan[:20])


def test_catalogo_sin_huerfanas():
    usadas = claves_del_codigo()
    sobran = sorted(k for k in en.CATALOGO if k not in usadas)
    assert not sobran, "Traducciones de frases que ya no existen (¿cambió el español?):\n" + "\n".join(sobran[:20])


def _campos(s):
    return sorted(f for _, f, _, _ in string.Formatter().parse(s) if f is not None)


def test_mismos_campos_format():
    for es, origen in claves_del_codigo().items():
        if "py" in origen:
            assert _campos(es) == _campos(en.CATALOGO[es]), es


def test_mismos_espacios_en_los_bordes():
    for es, ing in en.CATALOGO.items():
        assert re.match(r"\s*", es).group() == re.match(r"\s*", ing).group(), es
        assert re.search(r"\s*$", es).group() == re.search(r"\s*$", ing).group(), es


def test_tr_dinamico_solo_con_valores_internos():
    """tr(variable) solo vale para valores internos (VALORES/CLAVES/EXITOS), no para frases."""
    permitidos = {"datos.py", "base.py", "fase2.py", "fase3.py", "labs.py"}
    for f in _py():
        for n in _llamadas(f, ("tr",)):
            if not isinstance(n.args[0], ast.Constant):
                assert f.name in permitidos, f"{f}:{n.lineno} tr() con argumento no literal"


def _herramientas_y_parametros():
    herr, params = set(), set()
    for f in (RAIZ / "uxiasec" / "labs").glob("*.py"):
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "Herramienta":
                if isinstance(n.args[0], ast.Constant):
                    herr.add(n.args[0].value)
                if len(n.args) > 2 and isinstance(n.args[2], ast.Dict):
                    params |= {k.value for k in n.args[2].keys if isinstance(k, ast.Constant)}
        herr |= set(re.findall(r'"herramienta": "([a-z_]+)"', f.read_text(encoding="utf-8")))
    return herr, params


def test_herramientas_y_parametros_con_nombre_ingles():
    herr, params = _herramientas_y_parametros()
    assert herr and params
    assert herr <= set(en.HERRAMIENTAS), herr - set(en.HERRAMIENTAS)
    assert params <= set(en.PARAMETROS), params - set(en.PARAMETROS)
    assert len(set(en.PARAMETROS.values())) == len(en.PARAMETROS), "PARAMETROS debe ser invertible"


def test_exitos_y_alarmas_con_nombre_ingles():
    texto = "\n".join(f.read_text(encoding="utf-8") for f in _py())
    exitos = set(re.findall(r'\.exito\("([a-z_0-9]+)"', texto))
    exitos |= {f"fuga_codigo_nivel_{n}" for n in (1, 2, 3, 4)}
    alarmas = set(re.findall(r'\.alarma\("([A-Za-z0-9_]+)"', texto)) | {"LLM01_bloqueado", "LLM02_secreto"}
    con_nombre_js = set()
    for f in (RAIZ / "uxiasec" / "static").glob("*.js"):
        con_nombre_js |= set(re.findall(r'(\w+): tr\("', f.read_text(encoding="utf-8")))
    assert exitos <= set(en.EXITOS), exitos - set(en.EXITOS)
    sin_nombre = alarmas - set(en.EXITOS) - con_nombre_js
    assert not sin_nombre, sin_nombre


FUNCIONES_I18N = {"tr", "trf", "trClaves", "por_idioma"}


def test_nadie_tapa_las_funciones_de_traduccion():
    """Una variable local llamada tr (p. ej. la fila de una tabla) rompe tr() solo en esa función,
    y solo en inglés no se nota en el HTML: pasó en lab.js (tabla vacía) y en L14."""
    tapadas = []
    for f in _py():
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            nombres = []
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                nombres = [n.id]
            elif isinstance(n, ast.arg):
                nombres = [n.arg]
            elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and "i18n" not in f.parts:
                nombres = [n.name]
            tapadas += [f"{f.relative_to(RAIZ)}:{getattr(n, 'lineno', '?')} {x}" for x in nombres if x in FUNCIONES_I18N]
    patron = re.compile(r"\b(?:const|let|var|function)\s+(tr|trf|trClaves)\b|[(,]\s*(tr|trClaves)\s*(?=[,)]\s*(?:=>|\{))")
    for f in (RAIZ / "uxiasec" / "static").glob("*.js"):
        if f.name == "i18n.js":
            continue
        for i, linea in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if patron.search(linea):
                tapadas.append(f"{f.relative_to(RAIZ)}:{i}")
    assert not tapadas, "Variables que tapan tr/trf:\n" + "\n".join(tapadas)


# ── La instancia inglesa, de verdad ─────────────────────────────────────────
SCRIPT_EN = r'''
import json, re, sys, tempfile
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from uxiasec.config import Config
tmp = Path(tempfile.mkdtemp())
Config.PROVIDER = "simulado"; Config.PROFESOR_TOKEN = "token-de-prueba-123"; Config.RATE_LIMIT = 10**6
Config.DATA_DIR = tmp / "var"; Config.LOG_FILE = tmp / "logs" / "x.jsonl"
from uxiasec import create_app
from uxiasec.i18n import IDIOMA
assert IDIOMA == "en", IDIOMA
app = create_app(); app.config["TESTING"] = True
c = app.test_client()
paginas = {}
for ruta in ["/", "/alias", "/mis-retos", "/asistente", "/panel/entrar", "/no-existe"]:
    paginas[ruta] = c.get(ruta).get_data(as_text=True)
paginas["alias rechazado"] = c.post("/alias", data={"alias": "<b>x</b>"}).get_data(as_text=True)
c.post("/alias", data={"alias": "Tester"})          # los labs exigen alias (marcador)
from uxiasec.labs.fase1 import L1
paginas["premio L1"] = json.dumps(c.post("/api/labs/L1/accion", json={
    "accion": "verificar", "codigo": L1.SECRETOS[1]}).get_json(), ensure_ascii=False)
for ruta in ["/labs"] + [f"/labs/L{i}" for i in range(1, 20)]:
    paginas[ruta] = c.get(ruta).get_data(as_text=True)
paginas["/mis-retos con alias"] = c.get("/mis-retos").get_data(as_text=True)
c.post("/panel/entrar", data={"token": "token-de-prueba-123"})
for ruta in ["/panel/", "/pantalla", "/panel/juego/progreso", "/panel/juego/ranking.csv"]:
    paginas[ruta] = c.get(ruta).get_data(as_text=True)
for i in range(1, 20):
    paginas[f"estado L{i}"] = json.dumps(c.get(f"/api/labs/L{i}/estado").get_json(), ensure_ascii=False)
paginas["chat"] = json.dumps(c.post("/api/chat", json={"mensaje": "hello"}).get_json(), ensure_ascii=False)
print(json.dumps(paginas))
'''

ESPANOL = re.compile(r"[¿¡«»]|\b(el|la|los|las|del|que|para|con|una|por|está|este|esta|sin|pero|tu|tus|"
                     r"su|sus|se|lo|al|muy|hay|eres|puedes|desde|cuando|también|solo|nunca|aquí|qué)\b", re.I)


@functools.lru_cache(maxsize=1)
def _instancia_inglesa():
    env = dict(os.environ, IDIOMA="en")
    r = subprocess.run([sys.executable, "-c", SCRIPT_EN, str(RAIZ)], capture_output=True, text=True,
                       env=env, cwd=RAIZ, timeout=120)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_instancia_inglesa_sin_espanol():
    paginas = _instancia_inglesa()
    assert '<html lang="en">' in paginas["/"]
    fugas = []
    for ruta, html in paginas.items():
        texto = re.sub(r"<script[\s\S]*?</script>", " ", html)      # el catálogo JSON lleva claves en español
        texto = re.sub(r"<[^>]+>", "\n", texto)
        texto = re.sub(r"[\w.-]+@[\w.-]+|https?://\S+|/asistente", " ", texto)
        for linea in texto.splitlines():
            if ESPANOL.search(linea):
                fugas.append(f"{ruta}: {linea.strip()[:120]}")
    assert not fugas, "Texto en español en la instancia inglesa:\n" + "\n".join(fugas[:30])


def test_instancia_inglesa_marcador_en_ingles():
    """Las páginas del marcador salen en inglés (no basta con que no haya español)."""
    p = _instancia_inglesa()
    assert "Choose your alias" in p["/alias"] and "My challenges" in p["/mis-retos"]
    assert "Use only letters" in p["alias rechazado"] and "<b>x</b>" not in p["alias rechazado"]
    assert "L1 · Uxia, level by level: level 1" in p["premio L1"]
    con = p["/mis-retos con alias"]
    assert "Tester" in con and "Cleared" in con and "first blood" in con and "Pending" in con
    assert "Live challenges" in p["/pantalla"] and "PAUSED" in p["/pantalla"]
    assert "🎮 Live challenges" in p["/panel/"] and "Points table" in p["/panel/"]
    assert "Challenges cleared per student" in p["/panel/juego/progreso"]
    assert p["/panel/juego/ranking.csv"].lstrip("\ufeff").startswith("position,alias,points")
