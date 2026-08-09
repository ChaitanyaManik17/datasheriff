FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY src/ ./src/
COPY skills/ ./skills/
RUN pip install --no-cache-dir .

RUN useradd --create-home --uid 10001 datasheriff && mkdir -p /app/data && chown -R datasheriff:datasheriff /app
USER datasheriff

EXPOSE 8000

CMD ["uvicorn", "datasheriff.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
