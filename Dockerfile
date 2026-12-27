FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY pipeline pipeline
COPY ask ask
COPY data data
RUN pip install --no-cache-dir -e ".[ask]" && useradd --create-home app
USER app
ENV PORT=8000
CMD ["sh", "-c", "exec uvicorn ask.app:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'"]
