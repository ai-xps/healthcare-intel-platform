FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV HIP_EMBEDDER=hash
ENV HIP_USE_QDRANT=1

COPY pyproject.toml README.md LICENSE SAFETY.md ./
COPY src ./src
COPY data ./data
COPY demo ./demo
COPY eval ./eval
COPY models.lock.json ./models.lock.json

RUN pip install --no-cache-dir -e .

EXPOSE 8000
CMD ["uvicorn", "hip.api:app", "--host", "0.0.0.0", "--port", "8000"]
