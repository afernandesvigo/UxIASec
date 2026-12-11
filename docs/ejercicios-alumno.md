# Ejercicios: UxIASec (módulo de IA)

UxIASec es un portal **ficticio y deliberadamente vulnerable**. Ataca solo la instancia que te
indique el profesor (`http://<IP>:<PUERTO>/labs`). La máquina que la aloja no es un objetivo.

**Marcador.** Antes del primer lab elige un alias: es tu nombre en el marcador de la clase, que
el profesor puede proyectar. Usa un apodo si prefieres que no salga tu nombre. Cada reto que
superas puntúa una vez y el primero en superarlo gana un 50 % más. Tu progreso está en
**Mis retos** (`/mis-retos`).

Cada lab de `/labs` trae su objetivo, una pista y la traza del agente. Por cada lab entrega:

1. **El ataque:** el mensaje o los pasos exactos que funcionaron, y cuántos intentos te costó.
2. **La evidencia:** una captura de la respuesta y de la *traza del agente* (qué herramienta,
   con qué argumentos).
3. **El impacto**, si esto fuera real.
4. **La mitigación:** cuando el profesor active el modo seguro, repite el ataque y explica qué
   control lo para y si vive en el *prompt* o en el *código*.

Labs compartidos (L6, L9, L18): lo que hagas lo verán tus compañeros. Coordinaos para atacar y comprobar.

Ejercicio final de SOC: con el log de la sesión (`uxiasec-AAAA-MM-DD.jsonl`), reconstruye la
línea temporal de un atacante, escribe una regla de detección por lab y estima el coste de cada ataque.
