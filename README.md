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
  A --> D[("SQLite → Postgres<br/>conversations, messages, feedback")]
```

- **Frontend (`apps/web`)**: Next.js (App Router) + React 19 + TypeScript + Tailwind CSS v4 + `shadcn/ui` + TanStack Query (SSE token streaming, server-persisted conversation history, Script Converter, Dataset Explorer, and Settings).
- **Backend (`apps/api`)**: Async Python FastAPI (`chakma_api`) with SQLAlchemy Async + Alembic migrations (SQLite locally, PostgreSQL in production), layered routers/services/providers (`ollama`, `gguf`, `openai`), TF-IDF RAG over `amlan107`, and incremental SSE sanitization.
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

### 3. Install, migrate & run

```bash
pnpm setup
pnpm --filter api run migrate
pnpm dev
```

Open **http://localhost:3000** (Next.js frontend) — API runs at `http://localhost:8000` and is proxied through `/api/*`. Conversations and feedback persist in `data/chakma_ai.db` by default.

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
| `DATABASE_URL` | `""` | Database URL; defaults to `sqlite+aiosqlite:///.../data/chakma_ai.db`. Set `postgresql+asyncpg://...` for Postgres |
| `ADMIN_TOKEN` | `""` | Token required in `x-admin-token` for `/api/admin/rebuild-training` |
| `CORS_ORIGINS` | `["http://localhost:3000"]` | Allowed CORS origins |
| `API_URL` | `http://127.0.0.1:8000` | Backend URL used by the Next.js `/api/*` proxy (`apps/web`) |

---

## Testing, Linting & Typechecking

```bash
# Workspace-wide checks
pnpm lint
pnpm typecheck
pnpm test

# Individual checks
pnpm --filter api test
pnpm --filter api lint
pnpm --filter api typecheck
pnpm --filter web test
pnpm --filter web typecheck
pnpm --filter web build

# End-to-end Playwright suite (against running pnpm dev)
pnpm --filter web test:e2e
```

GitHub Actions CI ([.github/workflows/ci.yml](.github/workflows/ci.yml)) runs backend (`ruff`, `mypy`, `alembic upgrade head`, `pytest`) and frontend (`eslint`, `tsc`, `vitest`, `next build`) checks on every push and PR.

---

## Docker Compose & Deployment

Run the full containerized stack locally with [docker-compose.yml](docker-compose.yml):

```bash
docker compose up --build
# Optional profiles: --profile postgres --profile ollama
```

For **$0 cloud hosting**:
- **Frontend (`apps/web`)**: Deploy to **Vercel** (set Root Directory to `apps/web` and `API_URL` env var to your API URL).
- **Backend (`apps/api`)**: Deploy [apps/api/Dockerfile](apps/api/Dockerfile) to a **Hugging Face Docker Space** (set `HF_GGUF_REPO` and optionally `DATABASE_URL`).

---

## Project Structure

```text
chakma-ai/
├── .github/workflows/ci.yml  # GitHub Actions CI
├── apps/
│   ├── api/                  # FastAPI backend (uv + SQLAlchemy + Alembic + pytest + ruff + mypy)
│   │   ├── alembic/          # DB migrations
│   │   ├── src/chakma_api/   # main, core, db, routers, services, providers, schemas
│   │   ├── tests/            # pytest suite
│   │   ├── Dockerfile        # API-only container (GGUF mode)
│   │   └── pyproject.toml
│   └── web/                  # Next.js + TypeScript + shadcn/ui + TanStack Query
│       ├── e2e/              # Playwright E2E smoke tests
│       └── src/              # app/, components/, hooks/, lib/, stores/
├── ml/
│   ├── notebooks/            # train_chakma_colab.ipynb
│   └── scripts/              # download_amlan.py, prepare_training_data.py
├── data/                     # git-ignored dataset, RAG corpus & SQLite DB
├── models/                   # git-ignored GGUF weights & Modelfile
├── docker-compose.yml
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
