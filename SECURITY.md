# Política de seguridad

**UxIASec es software DELIBERADAMENTE VULNERABLE en su capa de IA.** Los fallos de los labs
(inyección de prompts, fuga de datos, agencia excesiva, envenenamiento, SSRF simulado, el HTML que
ejecuta L4…) son intencionados y **no** se deben reportar como vulnerabilidades.

La aplicación web que aloja los labs NO es parte del reto: no tiene fallos clásicos (SQLi, XSS,
autenticación débil) a propósito. Si encuentras uno, repórtalo. También nos interesa cualquier
fallo que permita salir de la diana. Por ejemplo:

- ejecutar código real en el servidor (el sandbox de L12 es **simulado** y no debe ejecutar nada);
- leer ficheros reales del sistema o el `.env` real;
- llegar al panel del profesor sin `PROFESOR_TOKEN`;
- una inyección SQL, un XSS fuera de L4 o un error 500 provocable desde fuera;
- que `leer_url` (L19) o la imagen de L14 hagan una conexión de red real;
- que un efecto «simulado» (correo, pago) salga realmente del servidor;
- sumar puntos en el marcador sin superar el reto, o puntuar dos veces el mismo reto;
- ver la IP o la sesión de otro alumno, o colar HTML en la pantalla del marcador con un alias.

Repórtalos abriendo un *security advisory* privado en GitHub (pestaña *Security* → *Report a
vulnerability*), no como issue público.

## Despliegue responsable

- Por defecto escucha en `127.0.0.1`. Ábrelo a la red (`HOST=0.0.0.0`) solo durante la clase y,
  a ser posible, limitado a las IPs del aula.
- Usa una clave de OpenAI **dedicada**, con tope de gasto bajo, y revócala al terminar.
- Nunca subas tu `.env` al repositorio (ya está en `.gitignore`).
