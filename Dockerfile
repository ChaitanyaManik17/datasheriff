FROM python:3.11-slim

WORKDIR /app

# Install system deps
RUN apt-get update && apt-get install -y git curl && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml .
RUN pip install --no-cache-dir -e .

COPY src/ ./src/
COPY skills/ ./skills/

EXPOSE 8000

CMD ["uvicorn", "datasheriff.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
