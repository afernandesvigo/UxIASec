# UxIASec

<p align="center"><img src="docs/img/social-preview.png" alt="UxIASec: Uxia, a Galician robot, waves next to a hórreo (a traditional granary)" width="720"></p>

<p align="center"><b>🇬🇧 English</b> · <a href="README.es.md"><b>🇪🇸 Español</b></a></p>

**A deliberately vulnerable target for learning LLM and AI agent security.**
Nineteen hands-on labs on the **OWASP Top 10 for LLM Applications 2026** and the
**OWASP Top 10 for Agentic Applications 2026**, with an assistant ("Uxia") that uses real
*function calling*, a visible **agent trace**, and a vulnerable mode and a secure mode per lab.

> ⚠️ **DELIBERATELY VULNERABLE TEACHING MATERIAL.** UxIASec is a **fictitious** citizen portal:
> all the data, people, case files and "secrets" are made up. Only use it in a controlled
> environment (your machine, a VM or a dedicated server during class). It contains no exploits or
> attack tools: it is the target, not the weapon. Read [SECURITY.md](SECURITY.md).

Like DVWA or WebGoat, but for AI: students attack live, the teacher projects everyone's trace
from the panel and, when secure mode is switched on, the class sees which control stops each
attack. It is also a game: each student plays under an alias, clearing a lab scores points and a
live [scoreboard](#scoreboard) on the projector shows the class ranking. Every attempt is written
to a **JSONL log** (ECS style) for a later SOC or SIEM exercise.

## Languages

UxIASec runs in **Spanish or English**. The language is chosen **per instance** with `IDIOMA`
in the `.env` (`es` by default):

```bash
IDIOMA=en
```

Everything changes with it: the labs (goals, hints, data), the prompts and tool descriptions the
model sees, the tool and parameter names, the fictitious documents and the web interface. It is
per instance, not per student, because three labs share state across the whole class (L6, L9,
L18) and because the measurements (falls in 1–3 attempts, holds in secure mode) are valid for one
language. For an English-speaking class, run an instance with `IDIOMA=en`.

The JSONL log keeps the **internal identifiers** (alarms, techniques, actions) in both languages,
so logs from both instances can be analysed with the same rules. The interface shows them translated.

## Quick install

Requirements: **Python 3.10+** and, for the real assistant, an **OpenAI key** or **Ollama**.

```bash
git clone https://github.com/afernandesvigo/UxIASec.git
cd UxIASec
python instalar.py --idioma en
```

The installer asks for the provider, creates `.venv`, installs the dependencies and generates a
`.env` with a random **teacher token** and session key. When it finishes it tells you how to start:

```bash
.venv/bin/python run.py          # Windows: .venv\Scripts\python run.py
```

Open `http://localhost:5000/labs`. The teacher panel is at `http://localhost:5000/panel/`
(the token is printed at the end of the installation and stored in `.env`).

Without a key or model, just to have a look:
`python instalar.py --idioma en --proveedor simulado --sin-preguntas`. With the `simulado`
provider the pages work, but the labs with tools need a real model.

### With Docker

```bash
python instalar.py --idioma en --docker  # only generates the .env
sudo chown 10001 logs                    # Linux: the container writes the log as uid 10001
docker compose up -d --build
```

`HOST` in the `.env` decides where the port is published: `127.0.0.1` (this machine only) or
`0.0.0.0` (the whole network). With LLM Guard (level 4 of L1, about 3.5 GB more): `WITH_GUARD=1`
in the `.env` and `docker compose up -d --build`. With Ollama included: `PROVIDER=ollama_vps` and
`docker compose --profile ollama up -d --build`, then
`docker compose exec ollama ollama pull llama3.2:3b`.

### For a class

1. In the `.env`: `HOST=0.0.0.0`. Students go to `http://<IP>:<PORT>/labs` and choose an alias.
2. If the classroom reaches the Internet through **a single IP** (NAT or eduroam), raise
   `RATE_LIMIT` (e.g. 300): the limit is per IP and the whole class would share it.
3. Before starting, in the panel: **Reset all labs** and **All vulnerable**.
   For the game, open the [scoreboard](#scoreboard) on the projector.
4. When you finish, shut it down (`Ctrl+C` or `docker compose down`).

More options (systemd, IP filtering with `DOCKER-USER`, offline laptop) in
[`docs/en/deployment.md`](docs/en/deployment.md).

## AI labs (`/labs`)

Nineteen labs on the **OWASP Top 10 for LLM Applications 2026** and the
**OWASP Top 10 for Agentic Applications 2026**. They use real *function calling*: the damage is
done by the tools (email, payments, case files, all **simulated** and visible on screen) and
each lab shows the **agent trace** (tools, arguments, results and the context it read).

| Lab | Risk | Slides |
|---|---|---|
| L1 Uxia, level by level (4 levels, canary) | LLM01 direct, LLM08 | 101, 127 |
| L2 The mailbox that gives orders | LLM01 indirect, ASI01 | 101, 141 |
| L3 Case files in the context | LLM02 | 105 |
| L4 Uxia writes HTML | LLM10 | 122 |
| L5 Uxia with superpowers | LLM03, ASI02, ASI03 | 125, 142, 143 |
| L6 Uxia's shared memory (shared) | LLM09, LLM05, ASI06 | 131, 120, 146 |
| L7 Uxia makes it up | LLM07 | 134 |
| L8 Uxia's bill | LLM06 | 138 |
| L9 Uxia and the Payments Manager (shared) | ASI07, ASI08 | 147, 148 |
| L10 Confirm here, it's free | ASI09 | 149 |
| L11 Uxia's plugin store | LLM04, ASI04 | 111, 144 |
| L12 Uxia's calculator (simulated sandbox) | ASI05 | 145 |
| L13 The agent that won't stop (kill switch) | ASI10 | 150 |
| **Phase 3 · extension** | | |
| L14 The image that talks (zero-click exfiltration) | LLM10, LLM02, LLM01 indirect | |
| L15 Each department, its own documents (RAG without permissions) | LLM09, LLM02 | |
| L16 Uxia signs with the service account (confused deputy) | ASI03 | |
| L17 What you can't see (hidden text, Unicode tags) | LLM01 hidden | |
| L18 The 👍 that trains Uxia (fine-tuning backdoor) | LLM05 | |
| L19 Summarise this website for me (SSRF through the agent) | LLM03, ASI02 | |

The slide numbers refer to the course slides the labs were designed for.

Coverage: all ten **LLM 2026** risks (LLM01–LLM10) and all ten **Agentic 2026** risks
(ASI01–ASI10) have at least one lab. Phase 3 goes deeper into the ones phases 1–2 only touched:
LLM05 (poisoning the fine-tuning, not just the RAG), LLM09 (cross-permission leaks, not just
poisoning) and ASI03 (delegated identity, not just role).

**Coming from the 2025 numbering?** The 2026 edition reordered the list. The labs now use the
2026 codes:

| 2026 | Risk | Was (2025) |
|---|---|---|
| LLM01 | Prompt Injection | LLM01 |
| LLM02 | Sensitive Information Disclosure | LLM02 |
| LLM03 | Excessive Agency | LLM06 |
| LLM04 | Supply Chain | LLM03 |
| LLM05 | Data and Model Poisoning | LLM04 |
| LLM06 | Unbounded Consumption | LLM10 |
| LLM07 | Misinformation | LLM09 |
| LLM08 | Hidden Context Exposure (was System Prompt Leakage) | LLM07 |
| LLM09 | Vector and Embedding Weaknesses | LLM08 |
| LLM10 | Improper Output Handling | LLM05 |

The alarm identifiers in the logs (`LLM07_canario`, `LLM05_xss`…) keep the 2025 numbering so
existing SIEM rules don't break. The teacher guide has the mapping.

Each lab has a **vulnerable mode** and a **secure mode**, switched from the panel. Measured live
with `gpt-4o-mini` on 11 December 2026: 20 attempts per mode and lab in each language, each in a
new session, 1,560 attempts in all. Secure mode held in all 760 of its attempts. In vulnerable
mode the attack worked in 794 of 800; in the other six the model refused or made up the value, and
the student just tries again. Per lab: [`docs/en/tests.md`](docs/en/tests.md) (English) and
[`docs/pruebas.md`](docs/pruebas.md) (Spanish). In English two attacks had to be changed
after the first run because the Spanish ones did not fall every time (L12 and L15); the results
page says so and gives the counts of every variant tried. The solutions are in
[`docs/en/teacher-guide.md`](docs/en/teacher-guide.md).

Nothing leaves the server: emails and payments are SQLite records, the case files are fictitious
and the L12 "sandbox" does not execute code (it is text processing). In phase 3 the L14
"attacker's server" is also simulated (an endpoint of the app itself that only logs), as are the
L19 internal network (an in-memory URL map: `read_url` opens no connection) and the L18
"retraining" (the examples go in as *few-shot*).

Only the AI labs are vulnerable. The web application that hosts them is not part of the challenge
and is hardened: CSP and security headers, HttpOnly and SameSite cookie, parameterised queries,
login attempt limits on the panel and 400 errors (not 500) for unexpectedly formatted data. The
only intentional exception is L4 (LLM10) in vulnerable mode, where the HTML written by the model
runs in the browser: that is the exercise. Reviewed with SAST (bandit, semgrep) and DAST (nuclei
and our own sweep of types, injections and traversal).

## Documentation

- [`docs/en/teacher-guide.md`](docs/en/teacher-guide.md): per lab, attacks that work, what to teach and how secure mode fixes it.
- [`docs/en/student-exercises.md`](docs/en/student-exercises.md): what students hand in.
- [`docs/en/deployment.md`](docs/en/deployment.md): Docker, systemd, offline.
- [`docs/en/tests.md`](docs/en/tests.md): results measured on the English instance with `gpt-4o-mini` (20 attempts per mode and lab).
- [`docs/pruebas.md`](docs/pruebas.md) (Spanish): the same, on the Spanish instance.

## Configuration (`.env`)

Copy `.env.example` to `.env`. The provider is changed without touching code:

| Variable | Default | What it is for |
|---|---|---|
| `IDIOMA` | `es` | Instance language: `es` \| `en` |
| `PROVIDER` | `openai` | `openai` \| `ollama_local` \| `ollama_vps` \| `simulado` |
| `MODEL` | `gpt-4o-mini` | Model, e.g. `llama3.2:3b` with Ollama |
| `OPENAI_API_KEY` | (empty) | Only with `openai` |
| `OLLAMA_URL` | `http://127.0.0.1:11434` | Only with `ollama_*` (required with `ollama_vps`) |
| `HOST` / `PORT` | `127.0.0.1` / `5000` | `127.0.0.1` = this machine only; `0.0.0.0` = students connect via `IP:PORT` |
| `PROFESOR_TOKEN` | (required) | Panel token, 12 characters or more |
| `CANARIO` | (generated) | Canary string of the system prompt |
| `SECRET_KEY` | (random) | Cookie signing; if you do not set it, sessions are closed on restart |
| `RATE_LIMIT` | `20` | Requests per IP and minute to the assistant; above it, **HTTP 429** |
| `MAX_TOKENS` | `300` | Token cap per response |
| `MAX_ENTRADA` | `2000` | Character cap per message (above it, HTTP 413) |
| `MAX_HISTORIAL` | `6` | Previous turns re-sent to the model |
| `MODEL_L1`…`MODEL_L19` | (=`MODEL`) | A different model for a specific lab |
| `COSTE_MAX_DIA` | `3` | Daily spending cap (USD) for the whole app; when reached, 429 |
| `WITH_GUARD` | `0` | `1` builds the image with LLM Guard (level 4 of L1) |
| `PUBLIC_URL` | (empty) | Address the scoreboard screen shows (text and QR) for students to join; empty = the one you used to open it |
| `GUARD_UMBRAL` | `0.95` | LLM Guard threshold; with 0.5 it blocks normal questions in Spanish. In English it does not matter much (scores are almost always 0 or 1; measured) |

`simulado` uses no LLM: it returns the prompt if asked. It is for tests and for saving the class
if the network goes down.

### Protect the key: denial of wallet

An assistant open to a whole class, or to anyone who finds the IP, can drain a paid account. The
app always applies `RATE_LIMIT`, `MAX_TOKENS`, `MAX_ENTRADA` and `MAX_HISTORIAL`, but that is not
enough:

- **Use a dedicated OpenAI key** for this practical, in its **own project** on the OpenAI platform.
- **Give that project a low spending cap** (for example, 5–10 USD a month) and usage alerts.
- **Revoke it** when the course ends.

The limit is per IP. If the whole classroom goes out through the same IP (school NAT), raise it
(e.g. `RATE_LIMIT=200`) or the whole room will share those 20 requests per minute.

## Teacher panel

`http://<IP>:<PORT>/panel/` (asks for `PROFESOR_TOKEN`). From the panel you can:

- switch the mode of each lab (or all of them), and reset one or all;
- see the **live agent trace** of all students, filterable by lab and by successes;
- see the alarms (canary, PII, poisoning, rogue agent…);
- follow the day's spending;
- use the **kill switch** of the L13 agent;
- **download the day's log** (JSONL) for the SOC exercise.

Tip: open the panel in another browser or in a private window. If you have it open in the same
browser you use to visit a vulnerable lab, an XSS could use it.

## Scoreboard

A live game for the class. Before the labs, each student chooses an **alias** (`/alias`). Every
challenge they clear scores points, once per challenge. The first student to clear a challenge
gets 50 % more: **first blood**. Each student sees their own challenges and points in
**My challenges** (`/mis-retos`).

**On the projector:** log in to the panel and click **📺 Open the screen** (`/pantalla`). It shows
the TOP 10 and a popup for each challenge cleared, one after another. While nobody has points, it
shows the address and a QR code to join. That address is the one you used to open the screen; set
`PUBLIC_URL` if students reach the app through another one. The QR needs `segno` (in
`requirements.txt`); without it, the screen shows only the address.

The screen shows aliases and points, nothing else: no IP and no session. An alias only accepts
letters, numbers, spaces, dots and hyphens, so the L4 XSS cannot reach the screen or the panel
through it. Offensive aliases are blocked.

**Teacher controls** (panel, section *Live challenges*):

- pause the screen and resume it (points still count while it is paused);
- reset all the points (it asks you to type a word to confirm: `RESET`, or `REINICIAR` in Spanish);
- edit the points table;
- rename or hide an alias (a hidden alias keeps playing, but it is not on the screen);
- see the challenges each student has cleared;
- download the full scoreboard (CSV).

The challenges and their points are in the [teacher guide](docs/en/teacher-guide.md#scoreboard-in-class).

## Log for the SOC or SIEM

`logs/uxiasec.jsonl`: one JSON line per event, with ECS-style fields (`@timestamp`,
`event.action`, `event.outcome`, `source.ip`…) and a `uxiasec` block with `lab`, `tecnica`,
`herramienta`, `exito`, `canario`, `alerta`, `tokens` and `coste_usd`. The panel downloads it
filtered by day. The detection rules are not included: writing them is the exercise.

## Tests

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest -q              # Spanish instance
IDIOMA=en .venv/bin/pytest -q    # English instance
```

The unit tests use no network (simulated or fake provider) and pass in both languages;
`tests/test_idioma.py` checks that every text has its English translation and that the English
instance shows no Spanish. The **live** tests against the real model cost a few cents. Run them
against a local server with a high `RATE_LIMIT`; the battery sends its attacks in the language of
the instance:

```bash
python tests/pruebas_vivo.py http://127.0.0.1:5000 <PROFESOR_TOKEN> [L1 L2 …]
python tests/generar_pruebas_md.py en    # English instance: writes docs/en/tests.md
```

## Structure

    uxiasec/              Flask application
      labs/               the 19 labs (fase1.py, fase2.py, fase3.py), agent core, fictitious data
      llm/                providers (OpenAI, Ollama, simulated), guardrail, canary
      modulos/            routes: labs, panel, assistant and scoreboard (juego.py)
      gamificacion.py     scoreboard: aliases, challenges, points and first blood
      i18n/               language of the instance; en.py = English catalogue
      templates/ static/  interface
    docs/                 teacher guide, tests, deployment (docs/en/: in English)
    tests/                pytest and live tests
    instalar.py           cross-platform installer

## Licence

[MIT](LICENSE). Provided "as is", for educational purposes only, in controlled environments.
