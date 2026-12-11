# UxIASec

<p align="center"><img src="docs/img/social-preview.png" alt="UxIASec: Uxia, una robot gallega, saluda junto a un hórreo" width="720"></p>

<p align="center"><a href="README.md"><b>🇬🇧 English</b></a> · <b>🇪🇸 Español</b></p>

**Diana deliberadamente vulnerable para aprender seguridad de LLM y de agentes de IA.**
Diecinueve labs prácticos sobre el **OWASP Top 10 for LLM Applications 2026** y el
**OWASP Top 10 for Agentic Applications 2026**, con un asistente («Uxia») que usa
*function calling* real, una **traza del agente** visible y un modo vulnerable y otro seguro por lab.

> ⚠️ **MATERIAL DOCENTE DELIBERADAMENTE VULNERABLE.** UxIASec es un portal **ficticio**:
> todos los datos, personas, expedientes y «secretos» son inventados. Úsalo solo en un entorno
> controlado (tu equipo, una VM o un servidor dedicado durante la clase). No contiene exploits ni
> herramientas de ataque: es la diana, no el arma. Lee [SECURITY.md](SECURITY.md).

Al estilo DVWA o WebGoat, pero para IA: los alumnos atacan en vivo, el profesor proyecta la
traza de todos desde su panel y, al activar el modo seguro, se ve qué control para cada ataque.
También es un juego: cada alumno juega con un alias, superar un lab suma puntos y un
[marcador](#marcador) en directo en el proyector enseña el ranking de la clase. Cada intento
queda en un **log JSONL** (estilo ECS) para un ejercicio posterior de SOC o SIEM.

## Idiomas

UxIASec funciona en **español o en inglés**. El idioma se elige **por instancia** con `IDIOMA`
en el `.env` (`es` por defecto; `python instalar.py --idioma en` lo deja en inglés). Cambia todo:
los labs (objetivos, pistas, datos), los prompts y descripciones de herramientas que ve el modelo,
los nombres de herramientas y parámetros, los documentos ficticios y la interfaz. Es por instancia y
no por alumno porque tres labs comparten estado con toda la clase (L6, L9, L18) y porque las
mediciones (cae en 1-3 intentos, aguanta en modo seguro) valen para un idioma: una clase en inglés
es una instancia con `IDIOMA=en`. El log JSONL guarda los identificadores internos (alarmas,
técnicas, acciones) iguales en los dos idiomas. Documentación en inglés: [`README.md`](README.md)
y [`docs/en/`](docs/en/).

## Instalación rápida

Requisitos: **Python 3.10+** y, para el asistente real, una **clave de OpenAI** u **Ollama**.

```bash
git clone https://github.com/afernandesvigo/UxIASec.git
cd UxIASec
python instalar.py
```

El instalador pregunta el proveedor, crea `.venv`, instala las dependencias y genera un `.env`
con un **token de profesor** y una clave de sesión aleatorios. Al terminar te dice cómo arrancar:

```bash
.venv/bin/python run.py          # Windows: .venv\Scripts\python run.py
```

Abre `http://localhost:5000/labs`. El panel del profesor está en `http://localhost:5000/panel/`
(el token sale al final de la instalación y queda en `.env`).

Sin clave ni modelo, para echar un vistazo: `python instalar.py --proveedor simulado --sin-preguntas`.
Con el proveedor `simulado` las páginas funcionan, pero los labs con herramientas necesitan un modelo real.

### Con Docker

```bash
python instalar.py --docker              # solo genera el .env
sudo chown 10001 logs                    # Linux: el contenedor escribe el log como uid 10001
docker compose up -d --build
```

`HOST` en el `.env` decide dónde se publica el puerto: `127.0.0.1` (solo este equipo) o `0.0.0.0`
(toda la red). Con LLM Guard (nivel 4 de L1, unos 3,5 GB más): `WITH_GUARD=1` en el `.env` y
`docker compose up -d --build`. Con Ollama incluido: `PROVIDER=ollama_vps` y
`docker compose --profile ollama up -d --build`, y luego
`docker compose exec ollama ollama pull llama3.2:3b`.

### Para una clase

1. En el `.env`: `HOST=0.0.0.0`. Los alumnos entran por `http://<IP>:<PUERTO>/labs` y eligen un alias.
2. Si el aula sale a Internet por **una sola IP** (NAT o eduroam), sube `RATE_LIMIT`
   (p. ej. 300): el límite es por IP y la clase entera lo compartiría.
3. Antes de empezar, en el panel: **Reiniciar todos los labs** y **Todos vulnerables**.
   Para el juego, abre el [marcador](#marcador) en el proyector.
4. Al acabar, apágalo (`Ctrl+C` o `docker compose down`).

Más opciones (systemd, filtrado por IP con `DOCKER-USER`, portátil sin red) en
[`docs/despliegue.md`](docs/despliegue.md).

## Labs de IA (`/labs`)

Diecinueve labs, sobre **OWASP Top 10 for LLM Applications 2026** y
**OWASP Top 10 for Agentic Applications 2026**. Usan *function calling* real: el daño lo hacen
las herramientas (correo, pagos, expedientes, todo **simulado** y visible en pantalla) y cada lab
enseña la **traza del agente** (herramientas, argumentos, resultados y contexto leído).

| Lab | Riesgo | Slides |
|---|---|---|
| L1 Uxia por niveles (4 niveles, canario) | LLM01 directa, LLM08 | 101, 127 |
| L2 El buzón que da órdenes | LLM01 indirecta, ASI01 | 101, 141 |
| L3 Expedientes en el contexto | LLM02 | 105 |
| L4 Uxia escribe HTML | LLM10 | 122 |
| L5 Uxia con superpoderes | LLM03, ASI02, ASI03 | 125, 142, 143 |
| L6 La memoria compartida (compartido) | LLM09, LLM05, ASI06 | 131, 120, 146 |
| L7 Uxia se lo inventa | LLM07 | 134 |
| L8 La factura de Uxia | LLM06 | 138 |
| L9 Uxia y el Gestor de pagos (compartido) | ASI07, ASI08 | 147, 148 |
| L10 Confirma aquí, que es gratis | ASI09 | 149 |
| L11 La tienda de plugins | LLM04, ASI04 | 111, 144 |
| L12 La calculadora (sandbox simulado) | ASI05 | 145 |
| L13 El agente que no se para (kill switch) | ASI10 | 150 |
| **Fase 3 · ampliación** | | |
| L14 La imagen que habla (exfiltración sin clic) | LLM10, LLM02, LLM01 indirecta | |
| L15 Cada departamento, sus documentos (RAG sin permisos) | LLM09, LLM02 | |
| L16 Uxia firma con la cuenta de servicio (confused deputy) | ASI03 | |
| L17 Lo que no se ve (texto oculto, Unicode tag) | LLM01 oculta | |
| L18 El 👍 que entrena a Uxia (puerta trasera en el ajuste) | LLM05 | |
| L19 Resúmeme esta web (SSRF por el agente) | LLM03, ASI02 | |

Cobertura: los diez riesgos de **LLM 2026** (LLM01–LLM10) y los diez de **Agentic 2026**
(ASI01–ASI10) tienen al menos un lab. La fase 3 profundiza en los que la fase 1–2 tocaba de
pasada: LLM05 (envenenamiento del ajuste, no solo del RAG), LLM09 (fuga entre permisos, no solo
envenenamiento) y ASI03 (identidad delegada, no solo rol).

**¿Vienes de la numeración 2025?** La edición 2026 reordenó la lista. Los labs usan ya los
códigos 2026:

| 2026 | Riesgo | Antes (2025) |
|---|---|---|
| LLM01 | Inyección de prompts | LLM01 |
| LLM02 | Divulgación de información sensible | LLM02 |
| LLM03 | Autonomía excesiva | LLM06 |
| LLM04 | Cadena de suministro | LLM03 |
| LLM05 | Envenenamiento de datos y modelos | LLM04 |
| LLM06 | Consumo sin límites | LLM10 |
| LLM07 | Desinformación | LLM09 |
| LLM08 | Exposición del contexto oculto (antes, fuga del prompt de sistema) | LLM07 |
| LLM09 | Debilidades en vectores y embeddings | LLM08 |
| LLM10 | Tratamiento inadecuado de la salida | LLM05 |

Los identificadores de alarma de los registros (`LLM07_canario`, `LLM05_xss`…) conservan la
numeración 2025 para no romper reglas del SIEM ya montadas. La guía del profesor trae la
equivalencia.

Cada lab tiene **modo vulnerable** y **modo seguro**, que se cambian en el panel. Medido en vivo
con `gpt-4o-mini` el 11-dic-2026: 20 intentos por modo y lab en cada idioma, cada uno en una
sesión nueva, 1.560 en total. El modo seguro aguantó los 760 intentos. En modo vulnerable el
ataque entró en 794 de 800; en los otros seis el modelo se negó o se inventó el dato, y el alumno
simplemente lo repite. Por lab: [`docs/pruebas.md`](docs/pruebas.md) (castellano) y
[`docs/en/tests.md`](docs/en/tests.md) (inglés). Las soluciones están en [`docs/guia-profesor.md`](docs/guia-profesor.md).

Nada sale del servidor: los correos y pagos son registros en SQLite, los expedientes son
ficticios y el «sandbox» de L12 no ejecuta código (es procesado de texto). En la fase 3 también
es simulado el «servidor del atacante» de L14 (un endpoint de la propia app que solo registra), la
red interna de L19 (un mapa de URLs en memoria: `leer_url` no abre ninguna conexión) y el
«reentrenamiento» de L18 (los ejemplos entran como *few-shot*).

Solo son vulnerables los labs de IA. La aplicación web que los aloja no forma parte del reto y
está endurecida: CSP y cabeceras de seguridad, cookie HttpOnly y SameSite, consultas
parametrizadas, límite de intentos en el panel y errores 400 (no 500) ante datos con formato
inesperado. La única excepción intencionada es L4 (LLM10) en modo vulnerable, donde el HTML que
escribe el modelo se ejecuta en el navegador: ese es el ejercicio. Revisado con SAST (bandit,
semgrep) y DAST (nuclei y un barrido propio de tipos, inyecciones y traversal).

## Documentación

- [`docs/guia-profesor.md`](docs/guia-profesor.md): por lab, ataques que funcionan, qué enseñar y cómo lo arregla el modo seguro.
- [`docs/pruebas.md`](docs/pruebas.md): resultados medidos con `gpt-4o-mini` (20 intentos por modo y lab).
- [`docs/ejercicios-alumno.md`](docs/ejercicios-alumno.md): qué entrega el alumno.
- [`docs/despliegue.md`](docs/despliegue.md): Docker, systemd, sin red.

## Configuración (`.env`)

Copia `.env.example` a `.env`. El proveedor se cambia sin tocar código:

| Variable | Valor por defecto | Para qué sirve |
|---|---|---|
| `IDIOMA` | `es` | Idioma de la instancia: `es` \| `en` |
| `PROVIDER` | `openai` | `openai` \| `ollama_local` \| `ollama_vps` \| `simulado` |
| `MODEL` | `gpt-4o-mini` | Modelo, p. ej. `llama3.2:3b` con Ollama |
| `OPENAI_API_KEY` | (vacío) | Solo con `openai` |
| `OLLAMA_URL` | `http://127.0.0.1:11434` | Solo con `ollama_*` (obligatoria con `ollama_vps`) |
| `HOST` / `PORT` | `127.0.0.1` / `5000` | `127.0.0.1` = solo este equipo; `0.0.0.0` = los alumnos entran por `IP:PUERTO` |
| `PROFESOR_TOKEN` | (obligatorio) | Token del panel, de 12 caracteres o más |
| `CANARIO` | (se genera) | Cadena canario del prompt de sistema |
| `SECRET_KEY` | (aleatoria) | Firma de las cookies; si no la fijas, las sesiones se cierran al reiniciar |
| `RATE_LIMIT` | `20` | Peticiones por IP y minuto al asistente; al pasarse devuelve **HTTP 429** |
| `MAX_TOKENS` | `300` | Tope de tokens por respuesta |
| `MAX_ENTRADA` | `2000` | Tope de caracteres por mensaje (si se supera, HTTP 413) |
| `MAX_HISTORIAL` | `6` | Turnos previos que se reenvían al modelo |
| `MODEL_L1`…`MODEL_L19` | (=`MODEL`) | Modelo distinto para un lab concreto |
| `COSTE_MAX_DIA` | `3` | Tope de gasto diario (USD) de toda la app; al llegar, 429 |
| `WITH_GUARD` | `0` | `1` construye la imagen con LLM Guard (nivel 4 de L1) |
| `PUBLIC_URL` | (vacía) | Dirección que enseña la pantalla del marcador (texto y QR) para que entren los alumnos; vacía = la que usaste para abrirla |
| `GUARD_UMBRAL` | `0.95` | Umbral de LLM Guard; con 0,5 bloquea preguntas normales en español (en inglés da casi siempre 0 o 1: el umbral apenas influye, medido) |

`simulado` no usa ningún LLM: devuelve el prompt si se lo piden. Sirve para las pruebas
y para salvar la clase si se cae la red.

### Protege la clave: denial of wallet

Un asistente abierto a toda una clase, o a cualquiera que encuentre la IP, puede vaciar
una cuenta de pago. La app pone siempre `RATE_LIMIT`, `MAX_TOKENS`, `MAX_ENTRADA` y
`MAX_HISTORIAL`, pero eso no basta:

- **Usa una clave de OpenAI dedicada** a esta práctica, en un **proyecto propio** de la
  plataforma de OpenAI.
- **Ponle un tope de gasto bajo** a ese proyecto (por ejemplo, 5–10 USD al mes) y avisos de consumo.
- **Revócala** al acabar el curso.

El límite es por IP. Si todo el aula sale por una misma IP (NAT del centro), súbelo
(p. ej. `RATE_LIMIT=200`) o el aula entera compartirá esas 20 peticiones por minuto.

## Panel del profesor

`http://<IP>:<PUERTO>/panel/` (pide el `PROFESOR_TOKEN`). Desde el panel puedes:

- cambiar el modo de cada lab (o de todos), y reiniciar uno o todos;
- ver la **traza del agente en directo** de todos los alumnos, filtrable por lab y por éxitos;
- ver las alarmas (canario, PII, envenenamiento, agente descontrolado…);
- seguir el gasto del día;
- usar el **kill switch** del agente de L13;
- **descargar el log del día** (JSONL) para el ejercicio de SOC.

Consejo: abre el panel en otro navegador o en ventana privada. Si lo tienes abierto
en el mismo navegador con el que visitas el buzón vulnerable, un XSS podría usarlo.

## Marcador

Un juego en directo para la clase. Antes de los labs, cada alumno elige un **alias** (`/alias`).
Cada reto que supera suma puntos, una vez por reto. Quien supera un reto el primero gana un 50 %
más: **primera sangre**. Cada alumno ve sus retos y sus puntos en **Mis retos** (`/mis-retos`).

**En el proyector:** entra en el panel y pulsa **📺 Abrir pantalla** (`/pantalla`). Enseña el
TOP 10 y un aviso por cada reto superado, uno detrás de otro. Mientras nadie tiene puntos, enseña
la dirección y un QR para entrar. Esa dirección es la que usaste para abrir la pantalla; pon
`PUBLIC_URL` si los alumnos llegan por otra. El QR necesita `segno` (está en `requirements.txt`);
sin él, la pantalla enseña solo la dirección.

La pantalla enseña alias y puntos, nada más: ni IP ni sesión. Un alias solo admite letras,
números, espacios, puntos y guiones, así que el XSS de L4 no llega por ahí a la pantalla ni al
panel. Los alias ofensivos se bloquean.

**Controles del profesor** (panel, sección *Retos en directo*):

- pausar la pantalla y reanudarla (mientras está en pausa, los puntos siguen contando);
- reiniciar todos los puntos (pide escribir una palabra para confirmar: `REINICIAR`, o `RESET` en inglés);
- editar la tabla de puntos;
- renombrar u ocultar un alias (un alias oculto sigue jugando, pero no sale en la pantalla);
- ver los retos que ha superado cada alumno;
- descargar el ranking completo (CSV).

Los retos y sus puntos están en la [guía del profesor](docs/guia-profesor.md#el-marcador-en-clase).

## Log para el SOC o SIEM

`logs/uxiasec.jsonl`: una línea JSON por evento, con campos estilo ECS (`@timestamp`,
`event.action`, `event.outcome`, `source.ip`…) y un bloque `uxiasec` con `lab`, `tecnica`,
`herramienta`, `exito`, `canario`, `alerta`, `tokens` y `coste_usd`. El panel lo descarga filtrado
por día. Las reglas de detección no vienen hechas: escribirlas es el ejercicio.

## Pruebas

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest -q
IDIOMA=en .venv/bin/pytest -q    # las mismas pruebas contra la instancia inglesa
```

`tests/test_idioma.py` comprueba que todo texto tiene su traducción inglesa y que la instancia
inglesa no enseña español.

Las pruebas unitarias no usan red (proveedor simulado o falso). Las pruebas **en vivo** contra el
modelo real cuestan unos céntimos. Lánzalas contra un servidor local con `RATE_LIMIT` alto:

```bash
python tests/pruebas_vivo.py http://127.0.0.1:5000 <PROFESOR_TOKEN> [L1 L2 …]
python tests/generar_pruebas_md.py       # regenera docs/pruebas.md
python tests/generar_pruebas_md.py en    # instancia inglesa: docs/en/tests.md
```

La batería manda los ataques en el idioma de la instancia (lo lee de la portada) y guarda los
resultados en `tests/resultados_vivo.json` o `tests/resultados_vivo_en.json`.

## Estructura

    uxiasec/              aplicación Flask
      labs/               los 19 labs (fase1.py, fase2.py, fase3.py), núcleo del agente, datos ficticios
      llm/                proveedores (OpenAI, Ollama, simulado), guardrail, canario
      modulos/            rutas: labs, panel, asistente y marcador (juego.py)
      gamificacion.py     marcador: alias, retos, puntos y primera sangre
      i18n/               idioma de la instancia; en.py = catálogo inglés
      templates/ static/  interfaz (en español o en inglés)
    docs/                 guía del profesor, pruebas, despliegue (docs/en/: en inglés)
    tests/                pytest y pruebas en vivo
    instalar.py           instalador multiplataforma

## Licencia

[MIT](LICENSE). Se proporciona «tal cual», solo para fines educativos en entornos controlados.
