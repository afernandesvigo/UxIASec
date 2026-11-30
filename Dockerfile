FROM python:3.12-slim

# Construir con LLM Guard:  docker build --build-arg WITH_GUARD=1 -t uxiasec .
ARG WITH_GUARD=0

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    DATA_DIR=/app/var LOG_FILE=/app/logs/uxiasec.jsonl HOST=0.0.0.0 PORT=5000

WORKDIR /app
COPY requirements.txt requirements-guard.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
 && if [ "$WITH_GUARD" = "1" ]; then \
      pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && \
      pip install --no-cache-dir -r requirements-guard.txt; fi

COPY . .
# Usuario sin privilegios: si la diana cae, el atacante no es root en el contenedor.
RUN useradd --create-home --uid 10001 uxiasec \
 && mkdir -p /app/var /app/logs && chown -R uxiasec:uxiasec /app/var /app/logs
USER uxiasec
# Con LLM Guard, el modelo se descarga AHORA: en ejecución el disco es de solo lectura.
RUN if [ "$WITH_GUARD" = "1" ]; then \
      python -c "from llm_guard.input_scanners import PromptInjection; PromptInjection()"; fi
ENV HF_HUB_OFFLINE=1

EXPOSE 5000
CMD ["python", "run.py"]
