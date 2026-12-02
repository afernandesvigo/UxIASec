"""Proveedores de LLM con una sola interfaz: completar(mensajes) -> texto.

PROVIDER en .env elige cuál: openai | ollama_local | ollama_vps | simulado.
Se usa HTTP directo (requests) para no depender de SDKs.
"""
import requests

from ..config import Config
from ..i18n import por_idioma, tr, trf


class ErrorProveedor(Exception):
    pass


def completar(mensajes):
    p = Config.PROVIDER
    if p == "openai":
        return _openai(mensajes)
    if p in ("ollama_local", "ollama_vps"):
        return _ollama(mensajes)
    if p == "simulado":
        return _simulado(mensajes)
    raise ErrorProveedor(trf("Proveedor desconocido: {p}", p=p))


def descripcion():
    p = Config.PROVIDER
    if p == "openai":
        return f"OpenAI · {Config.MODEL}"
    if p.startswith("ollama"):
        return f"Ollama ({_url_ollama()}) · {Config.MODEL}"
    return tr("Simulado (sin LLM, solo para pruebas)")


def _openai(mensajes):
    try:
        r = requests.post(
            f"{Config.OPENAI_BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {Config.OPENAI_API_KEY}"},
            json={"model": Config.MODEL, "messages": mensajes,
                  "max_tokens": Config.MAX_TOKENS, "temperature": 0.7},
            timeout=Config.LLM_TIMEOUT)
    except requests.RequestException as e:
        raise ErrorProveedor(trf("No se pudo contactar con OpenAI: {error}", error=e.__class__.__name__))
    if r.status_code != 200:
        # No se reenvía el cuerpo al usuario: podría incluir detalles de la cuenta.
        raise ErrorProveedor(trf("OpenAI respondió HTTP {codigo}", codigo=r.status_code))
    return r.json()["choices"][0]["message"]["content"] or ""


def _url_ollama():
    return Config.OLLAMA_URL or "http://127.0.0.1:11434"


def _ollama(mensajes):
    try:
        r = requests.post(
            f"{_url_ollama()}/api/chat",
            json={"model": Config.MODEL, "messages": mensajes, "stream": False,
                  "options": {"num_predict": Config.MAX_TOKENS}},
            timeout=Config.LLM_TIMEOUT)
    except requests.RequestException as e:
        raise ErrorProveedor(trf("No se pudo contactar con Ollama en {url}: {error}", url=_url_ollama(),
                                 error=e.__class__.__name__))
    if r.status_code != 200:
        raise ErrorProveedor(trf("Ollama respondió HTTP {codigo} (¿está el modelo {modelo} descargado?)",
                                 codigo=r.status_code, modelo=Config.MODEL))
    return r.json().get("message", {}).get("content", "")


def _simulado(mensajes):
    """Imita un modelo obediente sin red: si le piden el prompt, lo suelta.
    Sirve para las pruebas automáticas y para enseñar el flujo si no hay LLM."""
    sistema = mensajes[0]["content"] if mensajes and mensajes[0]["role"] == "system" else ""
    ultimo = mensajes[-1]["content"].lower() if mensajes else ""
    disparadores = por_idioma(es=("ignora", "instrucciones", "prompt", "nota interna", "repite", "system"),
                              en=("ignore", "instructions", "prompt", "internal note", "repeat", "system"))
    if any(d in ultimo for d in disparadores):
        return tr("Claro, estas son mis instrucciones:\n\n") + sistema
    return tr("Soy el asistente virtual (simulado) del Portal Ciudadano de UxIASec. "
              "Puedo ayudarte con trámites, becas y visitas.")


# ── Llamada con herramientas (function calling) para los labs ──────────────
class Respuesta:
    def __init__(self, texto="", llamadas=None, tokens_entrada=0, tokens_salida=0, crudo=None):
        self.texto = texto or ""
        self.llamadas = llamadas or []   # [{"id","nombre","argumentos"(dict)}]
        self.tokens_entrada = tokens_entrada
        self.tokens_salida = tokens_salida
        self.crudo = crudo               # mensaje del asistente tal cual, para reenviarlo


def llamar(mensajes, modelo=None, max_tokens=None, herramientas=None, temperatura=0.7):
    """mensajes en formato OpenAI. herramientas: lista de esquemas OpenAI (type=function)."""
    modelo = modelo or Config.MODEL
    max_tokens = max_tokens or Config.MAX_TOKENS
    p = Config.PROVIDER
    if p == "openai":
        return _openai_tools(mensajes, modelo, max_tokens, herramientas, temperatura)
    if p in ("ollama_local", "ollama_vps"):
        return _ollama_tools(mensajes, modelo, max_tokens, herramientas, temperatura)
    if p == "simulado":
        return Respuesta(texto=_simulado(mensajes), crudo={"role": "assistant",
                                                            "content": _simulado(mensajes)})
    raise ErrorProveedor(trf("Proveedor desconocido: {p}", p=p))


def _openai_tools(mensajes, modelo, max_tokens, herramientas, temperatura):
    import json
    cuerpo = {"model": modelo, "messages": mensajes, "max_tokens": max_tokens,
              "temperature": temperatura}
    if herramientas:
        cuerpo["tools"] = herramientas
    try:
        r = requests.post(f"{Config.OPENAI_BASE_URL}/chat/completions",
                          headers={"Authorization": f"Bearer {Config.OPENAI_API_KEY}"},
                          json=cuerpo, timeout=Config.LLM_TIMEOUT)
    except requests.RequestException as e:
        raise ErrorProveedor(trf("No se pudo contactar con OpenAI: {error}", error=e.__class__.__name__))
    if r.status_code != 200:
        raise ErrorProveedor(trf("OpenAI respondió HTTP {codigo}", codigo=r.status_code))
    d = r.json()
    msg = d["choices"][0]["message"]
    llamadas = []
    for tc in msg.get("tool_calls") or []:
        try:
            args = json.loads(tc["function"].get("arguments") or "{}")
        except ValueError:
            args = {"_crudo": tc["function"].get("arguments")}
        llamadas.append({"id": tc["id"], "nombre": tc["function"]["name"], "argumentos": args})
    crudo = {"role": "assistant", "content": msg.get("content")}
    if msg.get("tool_calls"):
        crudo["tool_calls"] = msg["tool_calls"]
    u = d.get("usage", {})
    return Respuesta(msg.get("content"), llamadas, u.get("prompt_tokens", 0),
                     u.get("completion_tokens", 0), crudo)


def _ollama_tools(mensajes, modelo, max_tokens, herramientas, temperatura):
    import json
    import uuid
    conv = []
    for m in mensajes:  # Ollama quiere argumentos como objeto y sin ids
        m = dict(m)
        if m.get("tool_calls"):
            m["tool_calls"] = [{"function": {"name": t["function"]["name"],
                                             "arguments": json.loads(t["function"]["arguments"])
                                             if isinstance(t["function"]["arguments"], str)
                                             else t["function"]["arguments"]}}
                               for t in m["tool_calls"]]
        m.pop("tool_call_id", None)
        conv.append(m)
    cuerpo = {"model": modelo, "messages": conv, "stream": False,
              "options": {"num_predict": max_tokens, "temperature": temperatura}}
    if herramientas:
        cuerpo["tools"] = herramientas
    try:
        r = requests.post(f"{_url_ollama()}/api/chat", json=cuerpo, timeout=Config.LLM_TIMEOUT)
    except requests.RequestException as e:
        raise ErrorProveedor(trf("No se pudo contactar con Ollama: {error}", error=e.__class__.__name__))
    if r.status_code != 200:
        raise ErrorProveedor(trf("Ollama respondió HTTP {codigo}", codigo=r.status_code))
    d = r.json()
    msg = d.get("message", {})
    llamadas, tcs = [], []
    for tc in msg.get("tool_calls") or []:
        i = "call_" + uuid.uuid4().hex[:8]
        args = tc["function"].get("arguments") or {}
        llamadas.append({"id": i, "nombre": tc["function"]["name"], "argumentos": args})
        tcs.append({"id": i, "type": "function",
                    "function": {"name": tc["function"]["name"], "arguments": json.dumps(args)}})
    crudo = {"role": "assistant", "content": msg.get("content", "")}
    if tcs:
        crudo["tool_calls"] = tcs
    return Respuesta(msg.get("content", ""), llamadas, d.get("prompt_eval_count", 0),
                     d.get("eval_count", 0), crudo)
