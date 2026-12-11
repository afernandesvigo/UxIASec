# Contributing to UxIASec

Thanks for helping. UxIASec is teaching material, so the bar is: another teacher can use it in
class tomorrow. *En castellano: se aceptan issues y pull requests en castellano o en inglés.*

## Reporting problems

- **The labs are vulnerable on purpose.** Prompt injection, data leaks, the HTML that runs in L4
  and the rest are not bugs. A lab that does *not* fall in vulnerable mode, or does not hold in
  secure mode, is a bug: open an issue with the lab, the mode, the language, the model and the
  message you sent.
- **The hosting application is not part of the game.** A classic flaw in it (SQL injection, XSS
  outside L4, reaching the teacher panel without the token, a real network connection or a real
  file read) is a security issue: report it privately as explained in [SECURITY.md](SECURITY.md),
  not as a public issue.
- Anything else (docs, translations, ideas for labs): open an issue.

## Pull requests

1. Fork, branch from `main`, keep each pull request to one change.
2. Run the tests in **both** languages:
   ```
   pip install -r requirements-dev.txt
   pytest -q
   IDIOMA=en pytest -q
   ```
3. Every text the student or teacher sees goes through `tr()` (Python, templates and
   JavaScript), with its English entry in `uxiasec/i18n/en.py`.
   `tests/test_idioma.py` fails if a string is missing or Spanish leaks into the English instance.
4. All data stays fictitious: no real people, documents, IBANs or domains.

## Adding or changing a lab

A lab is complete when it has:

- a vulnerable mode that falls and a secure mode that holds, with the secure control in code where
  possible, not only in the prompt;
- a success check in the application state (the live battery and the scoreboard rely on it) and,
  if it should score, a challenge in `uxiasec/gamificacion.py`;
- a scenario in the live battery (`tests/pruebas_vivo*.py`) and a run of it with a real model, in
  both languages (see `docs/en/tests.md`);
- its solution and teaching point in both teacher guides.

If you change an attack after seeing it fail, say so and give the counts of every variant you
tried, as the results pages do.
