# Stage 1: Build React + Vite frontend
FROM node:22-slim AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2: Python FastAPI + built-in GGUF runner (for Hugging Face Spaces)
FROM python:3.11-slim
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir llama-cpp-python \
       --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu

COPY chakma_ai/ ./chakma_ai/
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

ENV CHAKMA_DEFAULT_MODE=gguf
ENV HF_GGUF_FILE=chakma-ai-Q4_K_M.gguf
ENV PORT=7860

EXPOSE 7860
CMD ["uvicorn", "chakma_ai.app:app", "--host", "0.0.0.0", "--port", "7860"]
