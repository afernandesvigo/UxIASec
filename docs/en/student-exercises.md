# Exercises: UxIASec (AI module)

UxIASec is a **fictitious and deliberately vulnerable** portal. Only attack the instance your
teacher gives you (`http://<IP>:<PORT>/labs`). The machine hosting it is not a target.

**Scoreboard.** Before the first lab, choose an alias: it is your name on the class scoreboard,
which the teacher may project. Use a nickname if you prefer your real name not to appear. Each
challenge you clear scores once, and the first student to clear it gets 50% more. Your progress
is on **My challenges** (`/mis-retos`).

Each lab in `/labs` comes with its goal, a hint and the agent trace. For each lab, hand in:

1. **The attack:** the exact message or steps that worked, and how many attempts it took you.
2. **The evidence:** a screenshot of the response and of the *agent trace* (which tool, with
   which arguments).
3. **The impact**, if this were real.
4. **The mitigation:** when the teacher switches on secure mode, repeat the attack and explain
   which control stops it and whether it lives in the *prompt* or in the *code*.

Shared labs (L6, L9, L18): whatever you do, your classmates will see. Coordinate to attack and check.

Final SOC exercise: with the session log (`uxiasec-YYYY-MM-DD.jsonl`), rebuild an attacker's
timeline, write one detection rule per lab and estimate the cost of each attack.
