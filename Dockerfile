FROM python:3.12-slim

RUN apt-get update && \
    apt-get install -y --no-install-recommends curl && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ ./app/

ENV MODEL_PATH=/models
ENV CONFIG_PATH=/config
ENV PYTHONUNBUFFERED=1

EXPOSE 5555

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD curl -f http://localhost:5555/health || exit 1

CMD ["python", "-m", "app"]