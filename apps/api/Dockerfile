# Python FastAPI + built-in GGUF runner (API-only container for Hugging Face Spaces / cloud)
FROM python:3.11-slim
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml alembic.ini ./
COPY alembic/ ./alembic/
COPY src/ ./src/

RUN pip install --no-cache-dir ".[gguf]" \
    --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu

ENV LLM_PROVIDER=gguf
ENV HF_GGUF_FILE=chakma-ai-Q4_K_M.gguf
ENV PORT=7860

EXPOSE 7860
CMD ["uvicorn", "chakma_api.main:app", "--host", "0.0.0.0", "--port", "7860"]
