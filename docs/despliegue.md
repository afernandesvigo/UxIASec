# Despliegue

## Opción A: Docker (recomendada en el VPS)

    cp .env.example .env          # rellena OPENAI_API_KEY (dedicada) y PROFESOR_TOKEN
    mkdir -p logs && sudo chown 10001 logs
    docker compose up -d --build
    docker compose logs -f uxiasec

Para apagar tras la clase: `docker compose down`. El estado (BD, canario, alias y puntos del
marcador) vive en el volumen `uxiasec-var`, así que el marcador sigue ahí la sesión siguiente.
Para empezar de cero: `docker compose down -v` o **Restablecer todo** desde el panel, que
borra también el marcador. Para borrar solo los puntos, usa **Reiniciar puntos** en la sección
del marcador del panel.

El contenedor corre como uid 10001, con el sistema de ficheros de solo lectura, sin
capacidades y con `no-new-privileges`. Solo escribe en `/app/var` (volumen) y en `/app/logs`.

### Limitar el acceso a las IPs del aula

Los puertos que publica Docker **no pasan por las reglas de `ufw`**. Para filtrar, usa la
cadena `DOCKER-USER`, que Docker respeta. Ejemplo, permitir solo `203.0.113.0/24`
(sustitúyela por la red del aula) y la IP del profesor:

    IF=eth0   # interfaz pública del VPS
    sudo iptables -I DOCKER-USER -i $IF -p tcp --dport 5000 -j DROP
    sudo iptables -I DOCKER-USER -i $IF -p tcp --dport 5000 -s 203.0.113.0/24 -j ACCEPT
    sudo iptables -I DOCKER-USER -i $IF -p tcp --dport 5000 -s <IP-profesor> -j ACCEPT

Las reglas no sobreviven a un reinicio salvo que las guardes (`iptables-persistent`).
Para quitarlas: `sudo iptables -D DOCKER-USER ...` con los mismos argumentos.

Nota: en la cadena `DOCKER-USER` ya se ha aplicado el DNAT, así que `--dport` es el
puerto **del contenedor** (5000), no necesariamente el publicado.

### Con LLM Guard

    docker compose build --build-arg WITH_GUARD=1
    docker compose up -d

La imagen ronda los 4–5 GB. El modelo se descarga durante el build y en ejecución
funciona sin red (`HF_HUB_OFFLINE=1`). El panel muestra qué motor está activo.

### Con Ollama en el mismo VPS

    # .env: PROVIDER=ollama_vps, MODEL=llama3.2:3b, OLLAMA_URL vacío (usa el servicio "ollama")
    docker compose --profile ollama up -d --build
    docker compose exec ollama ollama pull llama3.2:3b

El servicio `ollama` no publica puertos: solo lo ve la app.

## Opción B: systemd, sin Docker

    sudo useradd --system --create-home --home-dir /opt/uxiasec uxiasec
    sudo -u uxiasec git clone <repo> /opt/uxiasec/app
    cd /opt/uxiasec/app
    sudo -u uxiasec python3 -m venv .venv
    sudo -u uxiasec .venv/bin/pip install -r requirements.txt
    sudo -u uxiasec cp .env.example .env && sudo -u uxiasec chmod 600 .env   # edítalo

`/etc/systemd/system/uxiasec.service`:

    [Unit]
    Description=UxIASec (diana vulnerable, solo docencia)
    After=network-online.target

    [Service]
    User=uxiasec
    WorkingDirectory=/opt/uxiasec/app
    ExecStart=/opt/uxiasec/app/.venv/bin/python run.py
    Restart=on-failure
    NoNewPrivileges=true
    ProtectSystem=strict
    ProtectHome=true
    ReadWritePaths=/opt/uxiasec/app/var /opt/uxiasec/app/logs
    PrivateTmp=true

    [Install]
    WantedBy=multi-user.target

Después:

    sudo -u uxiasec mkdir -p /opt/uxiasec/app/var /opt/uxiasec/app/logs
    sudo systemctl daemon-reload && sudo systemctl start uxiasec

No lo dejes en `enable`: arráncalo para la clase y páralo al terminar.

## Portátil sin red

Prepáralo con red, una vez:

    pip install -r requirements.txt
    ollama pull llama3.2:3b
    # opcional, LLM Guard y su modelo:
    pip install -r requirements-guard.txt
    python -c "from llm_guard.input_scanners import PromptInjection; PromptInjection()"

En el aula, sin red: `.env` con `PROVIDER=ollama_local` y, si usas LLM Guard,
`export HF_HUB_OFFLINE=1`. Después, `python run.py`. Los alumnos de la misma red local
entran por `http://<IP-del-portátil>:5000`.

Si Ollama falla durante la clase, cambia a `PROVIDER=simulado` y reinicia: la demo del
canario sigue funcionando sin modelo.
