FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY scripts/ ./scripts/
COPY memesis/ ./memesis/
COPY examples/live/ ./examples/live/
CMD ["python", "-m", "scripts.x_mentions_worker"]
