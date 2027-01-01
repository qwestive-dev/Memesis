FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY scripts/ ./scripts/
COPY memesis/ ./memesis/
COPY examples/live/ ./examples/live/
COPY social/publisher.json ./social/publisher.json
CMD ["python", "-m", "scripts.x_auto_reply"]

