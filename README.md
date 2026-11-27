# Chakma AI

A clean dark-mode chatbot and multi-script toolkit for the **Chakma language (`ccp`)**, powered by a fine-tuned **Google Gemma 3 4B** model (`chakma-ai`) and `amlan107` RAG grounding.

---

## Architecture

- **Frontend (`frontend/`)**: React + Vite + Tailwind CSS + `lucide-react` icons (ChatGPT/Gemini-style dark UI, collapsible sidebar with Script Converter, Dataset Explorer, and Settings).
- **Backend (`chakma_ai/`)**: Python FastAPI serving the React build + `/api/chat`, `/api/transliterate`, `/api/dataset`, and `/api/ollama-status` (connects to local Ollama or any OpenAI-compatible Cloud API).
- **Training (`notebooks/train_chakma_colab.ipynb`)**: Free Google Colab T4 QLoRA fine-tuning + Drive persistence + low-RAM GGUF export.

*(Note: Model weights in `models/`, raw datasets in `data/`, `.venv/`, and `node_modules/` are excluded via `.gitignore`. Host code on **GitHub** and model weights `.gguf` on **Hugging Face**.)*

---

## Run Locally

1. **Build the React frontend** (already built if `frontend/dist/` exists):
   ```bash
   cd frontend && npm install && npm run build
   ```
2. **Load your GGUF into Ollama** (if not already created):
   ```bash
   cd models && ollama create chakma-ai -f Modelfile
   ```
3. **Start the FastAPI server:**
   ```bash
   .venv/bin/uvicorn chakma_ai.app:app --port 8000
   ```
   Open **http://localhost:8000**.

---

## Push Code to GitHub

```bash
git remote add origin https://github.com/<YOUR_USERNAME>/<YOUR_REPO>.git
git branch -M main
git push -u origin main
```

## Public Deployment Path
- **Frontend (`frontend/`)**: Deploy free to **Vercel** (`VITE_API_BASE=https://your-backend-url`).
- **Model Weights (`.gguf` / LoRA)**: Upload free to **Hugging Face**.
- **Public Inference**: Host `chakma_ai/` + weights on a **Hugging Face Space** (free CPU demo) or **Modal / RunPod Serverless** (fast GPU API).
