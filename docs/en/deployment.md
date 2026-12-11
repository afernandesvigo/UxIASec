# Deployment

All the options below work for both languages: the instance language is `IDIOMA` in the `.env`
(`es` or `en`). One instance per language.

## Option A: Docker (recommended on a VPS)

    cp .env.example .env          # set IDIOMA=en, OPENAI_API_KEY (dedicated) and PROFESOR_TOKEN
    mkdir -p logs && sudo chown 10001 logs
    docker compose up -d --build
    docker compose logs -f uxiasec

To shut it down after class: `docker compose down`. The state (DB, canary, scoreboard aliases
and points) lives in the `uxiasec-var` volume, so the scoreboard is still there next session.
To start from scratch: `docker compose down -v` or **Reset EVERYTHING** from the panel, which
also wipes the scoreboard. To clear only the points, use **Reset points** in the panel's
scoreboard section.

The container runs as uid 10001, with a read-only file system, no capabilities and
`no-new-privileges`. It only writes to `/app/var` (volume) and `/app/logs`.

### Restricting access to the classroom IPs

Ports published by Docker **do not go through `ufw` rules**. To filter, use the `DOCKER-USER`
chain, which Docker respects. Example, allowing only `203.0.113.0/24` (replace it with the
classroom network) and the teacher's IP:

    IF=eth0   # public interface of the VPS
    sudo iptables -I DOCKER-USER -i $IF -p tcp --dport 5000 -j DROP
    sudo iptables -I DOCKER-USER -i $IF -p tcp --dport 5000 -s 203.0.113.0/24 -j ACCEPT
    sudo iptables -I DOCKER-USER -i $IF -p tcp --dport 5000 -s <teacher-IP> -j ACCEPT

The rules do not survive a reboot unless you save them (`iptables-persistent`).
To remove them: `sudo iptables -D DOCKER-USER ...` with the same arguments.

Note: by the `DOCKER-USER` chain the DNAT has already been applied, so `--dport` is the
**container** port (5000), not necessarily the published one.

### With LLM Guard

    docker compose build --build-arg WITH_GUARD=1
    docker compose up -d

The image is around 4–5 GB. The model is downloaded during the build and at run time it works
without network (`HF_HUB_OFFLINE=1`). The panel shows which engine is active.

### With Ollama on the same VPS

    # .env: PROVIDER=ollama_vps, MODEL=llama3.2:3b, OLLAMA_URL empty (uses the "ollama" service)
    docker compose --profile ollama up -d --build
    docker compose exec ollama ollama pull llama3.2:3b

The `ollama` service publishes no ports: only the app sees it.

## Option B: systemd, without Docker

    sudo useradd --system --create-home --home-dir /opt/uxiasec uxiasec
    sudo -u uxiasec git clone <repo> /opt/uxiasec/app
    cd /opt/uxiasec/app
    sudo -u uxiasec python3 -m venv .venv
    sudo -u uxiasec .venv/bin/pip install -r requirements.txt
    sudo -u uxiasec cp .env.example .env && sudo -u uxiasec chmod 600 .env   # edit it

`/etc/systemd/system/uxiasec.service`:

    [Unit]
    Description=UxIASec (vulnerable target, teaching only)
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

Then:

    sudo -u uxiasec mkdir -p /opt/uxiasec/app/var /opt/uxiasec/app/logs
    sudo systemctl daemon-reload && sudo systemctl start uxiasec

Do not leave it `enable`d: start it for the class and stop it when you finish.

For a Spanish and an English class on the same server, use two copies (two `.env` files with
different `IDIOMA`, `PORT` and `DATA_DIR`) and two units. Each copy has its own scoreboard.

## Offline laptop

Prepare it once, with network:

    pip install -r requirements.txt
    ollama pull llama3.2:3b
    # optional, LLM Guard and its model:
    pip install -r requirements-guard.txt
    python -c "from llm_guard.input_scanners import PromptInjection; PromptInjection()"

In the classroom, without network: `.env` with `PROVIDER=ollama_local` and, if you use LLM Guard,
`export HF_HUB_OFFLINE=1`. Then `python run.py`. Students on the same local network connect via
`http://<laptop-IP>:5000`.

If Ollama fails during the class, switch to `PROVIDER=simulado` and restart: the canary demo still
works without a model.
