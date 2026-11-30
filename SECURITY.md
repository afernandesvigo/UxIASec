# Política de seguridad

**UxIASec es software DELIBERADAMENTE VULNERABLE.** Los fallos de los labs (inyección de
prompts, fuga de datos, agencia excesiva, XSS, SQLi…) son intencionados y **no** se deben
reportar como vulnerabilidades.

Sí nos interesa saber de fallos que permitan salir de la diana. Por ejemplo:

- ejecutar código real en el servidor (el sandbox de L12 es **simulado** y no debe ejecutar nada);
- leer ficheros reales del sistema o el `.env` real;
- llegar al panel del profesor sin `PROFESOR_TOKEN`;
- que un efecto «simulado» (correo, pago) salga realmente del servidor.

Repórtalos abriendo un *security advisory* privado en GitHub (pestaña *Security* → *Report a
vulnerability*), no como issue público.

## Despliegue responsable

- Por defecto escucha en `127.0.0.1`. Ábrelo a la red (`HOST=0.0.0.0`) solo durante la clase y,
  a ser posible, limitado a las IPs del aula.
- Usa una clave de OpenAI **dedicada**, con tope de gasto bajo, y revócala al terminar.
- Nunca subas tu `.env` al repositorio (ya está en `.gitignore`).
