# Chakma AI

A dark-mode chatbot and multi-script toolkit for the **Chakma language (`ccp`)**, powered by a fine-tuned **Google Gemma 3 4B** model (`chakma-ai`) and `amlan107` RAG grounding.

---

## Architecture

```mermaid
flowchart LR
  U["Browser"] --> W["apps/web<br/>Next.js 16 + TypeScript<br/>(UI + BFF Proxy)"]
  W -->|"SSE stream /api/chat/stream"| A["apps/api<br/>FastAPI (Python)"]
  A --> R["RAG Index<br/>TF-IDF over amlan107"]
  A --> T["Transliterator"]
  A --> P{"LLM Provider"}
  P --> O["Ollama (local)"]
  P --> G["llama-cpp GGUF"]
  P --> X["OpenAI-compatible API"]
```

- **Frontend (`apps/web`)**: Next.js (App Router) + React 19 + TypeScript + Tailwind CSS v4 + `shadcn/ui` (SSE token streaming, browser-persisted conversation history, Script Converter, Dataset Explorer, and Settings).
- **Backend (`apps/api`)**: Async Python FastAPI (`chakma_api`) with layered routers, services, and pluggable LLM providers (`ollama`, `gguf`, `openai`), TF-IDF RAG over `amlan107`, and incremental SSE sanitization.
- **ML & Training (`ml/`)**: Free Google Colab T4 QLoRA fine-tuning notebook and dataset download/preparation scripts.

---

## Quick Start (Local Testing)

### 1. Prerequisites

```bash
brew install uv pnpm
```

Create the local Ollama model (from `models/`):

```bash
cd models && ollama create chakma-ai -f Modelfile && cd ..
```

### 2. Configure environment

```bash
cp apps/api/.env.example apps/api/.env
```

### 3. Install & run

```bash
pnpm setup
pnpm dev
```

Open **http://localhost:3000** (Next.js frontend) — API runs at `http://localhost:8000` and is proxied through `/api/*`.

---

## Environment Variables (`apps/api/.env` & `.env.example`)

| Variable | Default | Description |
|---|---|---|
| `LLM_PROVIDER` | `ollama` | Active default provider (`ollama`, `gguf`, or `openai`) |
| `OLLAMA_URL` | `http://localhost:11434` | Local Ollama server URL |
| `OLLAMA_MODEL` | `chakma-ai` | Ollama model name |
| `OPENAI_BASE_URL` | `""` | OpenAI-compatible base URL (Groq, OpenRouter, etc.) |
| `OPENAI_API_KEY` | `""` | API key for the OpenAI-compatible endpoint |
| `OPENAI_MODEL` | `""` | Model ID for the OpenAI-compatible endpoint |
| `GGUF_PATH` | `""` | Optional explicit path to a `.gguf` model file |
| `HF_GGUF_REPO` | `""` | Hugging Face repo ID for GGUF download |
| `HF_GGUF_FILE` | `chakma-ai-Q4_K_M.gguf` | GGUF filename |
| `ADMIN_TOKEN` | `""` | Token required in `x-admin-token` for `/api/admin/rebuild-training` |
| `CORS_ORIGINS` | `["http://localhost:3000"]` | Allowed CORS origins |
| `API_URL` | `http://127.0.0.1:8000` | Backend URL used by the Next.js `/api/*` proxy (`apps/web`) |

---

## Testing & Linting

```bash
# Backend tests & lint
pnpm --filter api test
pnpm --filter api lint

# Frontend lint & production build
pnpm --filter web lint
pnpm --filter web build

# Run across workspace
pnpm lint
pnpm test
```

---

## Project Structure

```text
chakma-ai/
├── apps/
│   ├── api/                  # FastAPI backend (uv + pytest + ruff)
│   │   ├── src/chakma_api/   # main, core, routers, services, providers, schemas
│   │   ├── tests/            # pytest suite
│   │   ├── Dockerfile        # API-only container (GGUF mode)
│   │   └── pyproject.toml
│   └── web/                  # Next.js + TypeScript + shadcn/ui frontend
│       └── src/              # app/, components/, hooks/, lib/, stores/
├── ml/
│   ├── notebooks/            # train_chakma_colab.ipynb
│   └── scripts/              # download_amlan.py, prepare_training_data.py
├── data/                     # git-ignored dataset & RAG corpus
├── models/                   # git-ignored GGUF weights & Modelfile
├── package.json              # pnpm + Turborepo workspace scripts
├── pnpm-workspace.yaml
└── turbo.json
```

---

## Training & Data Scripts (`ml/`)

```bash
# Download dataset from Hugging Face
apps/api/.venv/bin/python ml/scripts/download_amlan.py

# Prepare RAG corpus + training JSONL
apps/api/.venv/bin/python ml/scripts/prepare_training_data.py
```

Fine-tuning notebook: [ml/notebooks/train_chakma_colab.ipynb](ml/notebooks/train_chakma_colab.ipynb).
