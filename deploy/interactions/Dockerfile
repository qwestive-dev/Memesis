FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY scripts/x_mentions.py scripts/interaction_memory.py scripts/x_mentions_worker.py ./scripts/
CMD ["python", "-m", "scripts.x_mentions_worker"]
