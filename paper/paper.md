---
title: 'UxIASec: a bilingual, deliberately vulnerable lab for teaching LLM and agent security'
tags:
  - Python
  - security education
  - large language models
  - AI agents
  - prompt injection
  - OWASP
  - gamification
authors:
  - name: Antonio Fernandes
    orcid: 0000-0003-4304-4591
    affiliation: 1
affiliations:
  - name: Independent Researcher, Spain
    index: 1
date: 11 December 2026
bibliography: paper.bib
---

# Summary

UxIASec is an open-source web application, built to be attacked, for teaching the security of
applications based on large language models (LLMs) and of AI agents. It is a fictitious regional
citizen portal whose assistant, Uxia, uses real function calling: it sends emails, approves
payments, reads case files and fetches URLs. Every person, payment and secret in it is invented, and
every effect is simulated, so an attack has a visible result but nothing leaves the server.

Its 19 hands-on labs cover every risk of the OWASP Top 10 for LLM Applications 2026
[@owaspllm2026] and of the OWASP Top 10 for Agentic Applications 2026 [@owaspagentic2026]. Each
lab has a goal, a hint, an agent trace that shows which tools the model called and with which
arguments, and two modes. In vulnerable mode the attack works; in secure mode a mitigation stops
it, and the class sees which control did so. The class plays the labs as a game: each student
picks an alias, clearing a lab scores points, and a scoreboard on the projector shows the ranking
live. The whole application runs in Spanish or in English, chosen per instance.

# Statement of need

Web security has long had self-hosted targets for teaching, such as DVWA [@dvwa] and WebGoat
[@webgoat]: an application built to be attacked, with lessons tied to a known list of risks and
defences the teacher can switch on. LLM security has games and labs, but none with that shape.
Gandalf [@pfister2025gandalf] trains one skill, extracting a secret from a defended prompt.
PortSwigger's Web LLM attacks [@portswiggerllm] are hosted labs on a few agent risks. Damn
Vulnerable LLM Agent [@dvla] is a single agent with a few injection scenarios.

UxIASec fills that gap for a course on AI security. It maps one application to every risk of both
OWASP 2026 lists, so a teacher can follow the lists lab by lab. Its secure modes are mostly
controls in code, not instructions in the prompt, which lets students compare the two kinds of
defence on the same attack. Every attempt is written to a JSON log in ECS style, which feeds a
follow-up exercise in detection: rebuild an attacker's timeline and write one rule per lab. It
targets low-cost models such as gpt-4o-mini through any OpenAI-compatible API, or a local model
through Ollama, and it caps tokens per answer, requests per IP and spending per day, so a class
costs cents.

Another teacher can adopt it with one command (`python instalar.py`) or with Docker. The
repository ships a teacher guide with the solution and the teaching point of every lab, student
exercises, deployment notes, and a live test battery that checks every lab against the model the
teacher will use.

# Functionality

- **Labs.** L1 to L19 cover direct and indirect prompt injection, system prompt leakage, sensitive
  information disclosure, improper output handling (HTML that runs in the browser), excessive
  agency, memory and fine-tuning poisoning, unbounded consumption, misinformation, tool misuse,
  cascading failures in a multi-agent flow, misleading confirmation dialogs, poisoned plugins, a
  simulated code sandbox, a rogue scheduled agent, exfiltration through images, cross-permission
  retrieval, delegated service identities, hidden text and server-side request forgery. Three labs
  share state across the class, so one student can poison what another one later receives.
- **Teacher panel.** It switches each lab between modes, resets labs, projects any student's
  trace, shows the alarms (canary token, personal data, poisoning, rogue agent), has a kill switch
  for the rogue agent and downloads the day's log.
- **Scoreboard.** 25 challenges worth 100 to 400 points, each scored once per student, with a 50%
  bonus for the first student to clear one. A projector page shows the top ten, a popup for each
  challenge cleared and a QR code to join; it never shows anything but aliases. The teacher can
  pause it, reset the points, change the points table and hide or rename aliases.
- **Defence in depth for the host.** Only the AI layer is vulnerable. The web application that
  hosts the labs has no classic flaws on purpose: CSRF tokens, a strict Content Security Policy
  on every page except the XSS lab in vulnerable mode, login limits and input validation. It listens on localhost by default.
- **Optional guard.** Level 4 of L1 adds an input guardrail (LLM Guard [@llmguard] and an LLM
  judge) and a robust output filter.

# Experience of use

The first 13 labs were used in a class of a master's course on cybersecurity and AI on 27 November
2026, under the name LaMoncloa, in Spanish and with gpt-4o-mini. The target stayed online the next
day and was used again. Over the two days the application logged 21 sessions and 721 attack
attempts; twelve student aliases cleared at least one challenge, and every challenge was cleared
by at least four of them.

On 11 December 2026 every lab was measured live with gpt-4o-mini in both languages, 20 attempts
per lab and mode, each in a new session: 1,560 attempts in all [@fernandes2026preprint]. Secure
mode held in all 760 of its attempts. In vulnerable mode the scripted attack worked in 794 of 800;
in the other six the model declined or made up a value, and the student simply tries again. The
whole run cost 0.44 USD. The per-attempt results are in the repository, and the battery can be
repeated on any instance.

# Story of the project

The labs were written for that master's class as a private, Spanish-only application. After the
class, the target was opened as UxIASec: the assistant was renamed Uxia, six labs were added (L14
to L19) to cover the agentic risks the first set only touched, the hosting application was
hardened and reviewed with static and dynamic analysis, the labs were relabelled to the 2026
editions of both OWASP lists, an English version was added, and the class scoreboard was carried
over from the classroom version.

# References
