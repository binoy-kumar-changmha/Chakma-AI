# Chakma AI

A clean dark-mode chatbot and multi-script toolkit for the **Chakma language (`ccp`)**, powered by a fine-tuned **Google Gemma 3 4B** model (`chakma-ai`) and `amlan107` RAG grounding.

---

## Architecture

- **Frontend (`frontend/`)**: React + Vite + Tailwind CSS + `lucide-react` icons (ChatGPT/Gemini-style dark UI, collapsible sidebar with Script Converter, Dataset Explorer, and Settings).
- **Backend (`chakma_ai/`)**: Python FastAPI serving the React build + `/api/chat` (Local Ollama, built-in `gguf` runner for Hugging Face Spaces, or any OpenAI-compatible Cloud API).
- **Training (`notebooks/train_chakma_colab.ipynb`)**: Free Google Colab T4 QLoRA fine-tuning + Drive persistence + low-RAM GGUF export.

---

## Run Locally (Mac M1 / Ollama)

```bash
cd frontend && npm install && npm run build && cd ..
cd models && ollama create chakma-ai -f Modelfile && cd ..
.venv/bin/uvicorn chakma_ai.app:app --port 8000
```

Open **http://localhost:8000**.

---

## Launch Publicly for \$0 (Hugging Face Spaces)

1. Create a free Model repo on [Hugging Face](https://huggingface.co/new) (e.g. `yourname/chakma-ai-gguf`) and upload `models/chakma-ai-Q4_K_M.gguf`.
2. Create a free Space at [huggingface.co/new-space](https://huggingface.co/new-space) → select **Docker (Blank)** + **CPU Basic (16 GB RAM, Free)**.
3. In your Space **Settings → Variables**, add:
   - `HF_GGUF_REPO` = `yourname/chakma-ai-gguf`
4. Push this repository to the Space (or connect via GitHub) — it builds `Dockerfile` and goes live automatically on port `7860`!

---

## Push Code to GitHub

```bash
git remote add origin https://github.com/<YOUR_USERNAME>/<YOUR_REPO>.git
git branch -M main
git push -u origin main
```
