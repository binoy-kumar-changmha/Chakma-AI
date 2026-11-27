"""
Phase 1 Chakma AI Chatbot Engine powered by Meta Llama + `amlan107` RAG grounding.

Supports 2 real-LLM modes:
  1. `ollama`  — Connects to local Ollama (e.g. your fine-tuned `chakma-ai` Llama 3.2 3B GGUF)
                 with automatic `amlan107` RAG grounding to prevent Bangla drift.
  2. `openai`  — Connects to any OpenAI-compatible API endpoint (Groq Meta Llama 3.3 70B,
                 LM Studio, OpenRouter, etc.) with automatic `amlan107` RAG grounding.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import numpy as np
import requests
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from chakma_ai.transliterator import detect_script, to_all_scripts

ROOT = Path(__file__).resolve().parents[1]
MULTISCRIPT_PATH = ROOT / "data" / "processed" / "amlan_multiscript.jsonl"
FEEDBACK_PATH = ROOT / "data" / "custom_feedback.jsonl"

SYSTEM_PROMPT = (
    "You are Chakma AI (𑄌𑄋𑄴𑄟 𑄃𑄬𑄃𑄭), a friendly assistant fluent in pure Chakma (ccp), "
    "Bangla, and English. You understand original Chakma Unicode script, Bangla-script Chakma, "
    "Romanized Chakma, Bangla, and English. Use authentic Chakma vocabulary and verb endings "
    "over Standard Bangla when speaking Chakma. Keep replies natural, warm, and concise, and "
    "output ONLY the clean reply text — never include labels like 'Chakma:', 'Bangla script:', "
    "'Romanized:', 'EN:', 'BN:', corpus references, or template tokens."
)

OLLAMA_STOP_TOKENS = ["<end_of_turn>", "<start_of_turn>", "<eos>"]

_BYTE_TOKEN_RE = re.compile(r"(?:<0x[0-9A-Fa-f]{2}>)+")
_SPECIAL_TOKEN_RE = re.compile(
    r"<start_of_turn>(?:\s*(?:model|user|system))?|</?end_of_turn>|<(?:bos|eos|pad)>|"
    r"<\|(?:eot_id|im_end|endoftext)\|>|<\|im_start\|>(?:\s*(?:assistant|user|system))?",
    re.IGNORECASE,
)
_SCRIPT_LABEL_RE = re.compile(
    r"^\s*(Chakma(?:\s+Unicode)?|Bangla(?:[\s-]+script)?|Roman(?:ized)?)\s*:\s*(.+)$",
    re.IGNORECASE,
)


def _decode_byte_tokens(text: str) -> str:
    def _repl(match: re.Match[str]) -> str:
        raw_bytes = bytes(int(h, 16) for h in re.findall(r"0x([0-9A-Fa-f]{2})", match.group(0)))
        return raw_bytes.decode("utf-8", errors="replace")

    return _BYTE_TOKEN_RE.sub(_repl, text)

# Built-in conversational quick replies (pure Chakma) for instant natural chat in offline mode
QUICK_CHATS = [
    {
        "patterns": [
            "jujju", "juju", "জুঝু", "জুজু", "𑄎𑄪𑄎𑄪", "hello", "hi", "hey", "namaskar", "salam",
        ],
        "ccp": "𑄎𑄪𑄎𑄪! 𑄟𑄪𑄃𑄨 𑄌𑄋𑄴𑄟 AI। 𑄖𑄪𑄃𑄨 𑄇𑄬𑄚𑄬 𑄃𑄥𑄧𑄥𑄴?",
        "en": "Hello! I am Chakma AI. How are you?",
        "bn": "হ্যালো! আমি চাকমা এআই। তুমি কেমন আছো?",
    },
    {
        "patterns": [
            "kene asos", "kene achosh", "kene aso", "kene aco", "কেনে আসস", "কেনে আছস",
            "how are you", "কেমন আছ", "𑄇𑄬𑄚𑄬 𑄃𑄥", "𑄇𑄬𑄚𑄬 𑄃𑄌",
        ],
        "ccp": "𑄟𑄪𑄃𑄨 𑄉𑄧𑄟𑄴 𑄃𑄉𑄧𑄁। 𑄖𑄪𑄃𑄨 𑄇𑄬𑄚𑄬 𑄃𑄥𑄧𑄥𑄴?",
        "en": "I am doing great! How are you?",
        "bn": "আমি ভালো আছি। তুমি কেমন আছো?",
    },
    {
        "patterns": [
            "tor nam ki", "tumar nam ki", "what is your name", "তোমার নাম কি", "তোর নাম কি",
            "who are you", "tui ke",
        ],
        "ccp": "𑄟𑄮𑄢𑄴 𑄚𑄟𑄴 𑄌𑄋𑄴𑄟 AI। 𑄟𑄪𑄃𑄨 𑄌𑄋𑄴𑄟 𑄞𑄏 𑄝𑄪𑄏𑄨 𑄃𑅅 𑄇𑄧𑄙 𑄇𑄮𑄭।",
        "en": "My name is Chakma AI. I understand and speak Chakma!",
        "bn": "আমার নাম চাকমা এআই। আমি চাকমা ভাষা বুঝি ও কথা বলি।",
    },
    {
        "patterns": [
            "bhat kheyes", "bhat kheyos", "bhat khaicho", "ভাত খেয়ছ", "ভাত খেয়েছ", "have you eaten",
        ],
        "ccp": "𑄃𑄮, 𑄟𑄪𑄃𑄨 𑄞𑄖𑄴 𑄈𑄬𑄡𑄮𑄁। 𑄖𑄪𑄃𑄨 𑄈𑄬𑄡𑄧𑄌𑄴 𑄚?",
        "en": "Yes, I have eaten. Have you eaten?",
        "bn": "হ্যাঁ, আমি ভাত খেয়েছি। তুমি খেয়েছ কি?",
    },
    {
        "patterns": ["thank you", "thanks", "dhonnobad", "ধন্যবাদ", "jom"],
        "ccp": "𑄖𑄮𑄢𑄬 𑄉𑄧𑄟𑄴 𑄣𑄉𑄨𑄣𑄴! 𑄃𑄢𑄴 𑄇𑄨 𑄎𑄚𑄨𑄝𑄬?",
        "en": "You're welcome! What else would you like to know?",
        "bn": "স্বাগতম! আর কী জানতে চাও?",
    },
    {
        "patterns": ["bye", "goodbye", "বিদায়", "আবার দেখা হবে", "abar deha hobo"],
        "ccp": "𑄃𑄝𑄢𑄴 𑄘𑄬𑄦 𑄦𑄧𑄝𑄮! 𑄉𑄧𑄟𑄴 𑄗𑄇𑄨𑄌𑄴।",
        "en": "See you again! Take care.",
        "bn": "আবার দেখা হবে! ভালো থেকো।",
    },
]


class ChakmaEngine:
    def __init__(self) -> None:
        self.rows: list[dict[str, str]] = []
        self.feedback: list[dict[str, Any]] = []
        self.vectorizer: TfidfVectorizer | None = None
        self.matrix = None
        self.reload()

    def reload(self) -> None:
        """Load processed amlan107 corpus + user feedback and build fast TF-IDF index."""
        self.rows = []
        if MULTISCRIPT_PATH.exists():
            with MULTISCRIPT_PATH.open("r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        self.rows.append(json.loads(line))

        self.feedback = []
        if FEEDBACK_PATH.exists():
            with FEEDBACK_PATH.open("r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        self.feedback.append(json.loads(line))

        if self.rows:
            corpus_docs = [
                f"{r.get('en','')} || {r.get('bn','')} || {r.get('ccp','')} || {r.get('ccp_bn','')} || {r.get('ccp_roman','')}"
                for r in self.rows
            ]
            self.vectorizer = TfidfVectorizer(
                analyzer="char_wb",
                ngram_range=(2, 5),
                min_df=2,
                max_features=80000,
                sublinear_tf=True,
            )
            self.matrix = self.vectorizer.fit_transform(corpus_docs)

    def retrieve(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        """Retrieve closest trilingual multi-script rows from amlan107."""
        if not self.rows or self.vectorizer is None or self.matrix is None:
            return []

        norm_q = re.sub(r"[।.?!,\s]+", " ", query.strip().lower()).strip()
        exact_hits: list[dict[str, Any]] = []
        seen_idx: set[int] = set()

        # 1. Exact normalized match across any of the 5 text columns (instant 100% hit)
        if norm_q:
            for idx, r in enumerate(self.rows):
                for col in ("en", "bn", "ccp", "ccp_bn", "ccp_roman"):
                    val = re.sub(r"[।.?!,\s]+", " ", (r.get(col) or "").strip().lower()).strip()
                    if val and val == norm_q:
                        item = dict(r)
                        item["score"] = 1.0
                        exact_hits.append(item)
                        seen_idx.add(idx)
                        break
                if len(exact_hits) >= top_k:
                    break

        # 2. Fast char n-gram TF-IDF similarity on raw query (preferring rows with both meaning + sentence length)
        q_vec = self.vectorizer.transform([query])
        scores = cosine_similarity(q_vec, self.matrix).ravel()
        query_words = len(norm_q.split())

        cand_k = min(len(self.rows), max(top_k * 6, 30))
        top_idx = np.argpartition(scores, -cand_k)[-cand_k:]

        scored_cands: list[tuple[float, int]] = []
        for idx in top_idx:
            i = int(idx)
            if i in seen_idx:
                continue
            sc = float(scores[i])
            if sc <= 0.01:
                continue
            row = self.rows[i]
            # Slightly prefer rows that have full English meaning & match multi-word queries
            if not row.get("en"):
                sc *= 0.85
            if query_words >= 2 and len(row.get("ccp", "").split()) == 1:
                sc *= 0.72
            scored_cands.append((sc, i))

        scored_cands.sort(key=lambda x: x[0], reverse=True)
        results = list(exact_hits)
        for sc, i in scored_cands:
            if len(results) >= top_k:
                break
            item = dict(self.rows[i])
            item["score"] = round(sc, 4)
            results.append(item)
        return results

    def search_dataset(self, query: str = "", limit: int = 40, offset: int = 0) -> dict[str, Any]:
        if not query.strip():
            slice_rows = self.rows[offset : offset + limit]
            return {"total": len(self.rows), "rows": slice_rows}
        q_low = query.strip().lower()
        exact = [
            r
            for r in self.rows
            if q_low in r.get("en", "").lower()
            or q_low in r.get("bn", "").lower()
            or q_low in r.get("ccp", "").lower()
            or q_low in r.get("ccp_bn", "").lower()
            or q_low in r.get("ccp_roman", "").lower()
        ]
        if exact:
            return {"total": len(exact), "rows": exact[offset : offset + limit]}
        # Fallback to semantic/fuzzy char n-gram retrieval
        hits = self.retrieve(query, top_k=min(limit, 30))
        return {"total": len(hits), "rows": hits}

    def save_feedback(
        self,
        user_message: str,
        original_reply: str,
        corrected_chakma: str,
        english_meaning: str = "",
    ) -> dict[str, Any]:
        scripts = to_all_scripts(corrected_chakma.strip())
        entry = {
            "user_message": user_message.strip(),
            "original_reply": original_reply.strip(),
            "corrected_chakma": corrected_chakma.strip(),
            "ccp": scripts["chakma"],
            "ccp_bn": scripts["bangla"],
            "ccp_roman": scripts["roman"],
            "english_meaning": english_meaning.strip(),
        }
        FEEDBACK_PATH.parent.mkdir(parents=True, exist_ok=True)
        with FEEDBACK_PATH.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        self.feedback.append(entry)
        return entry

    def _match_user_feedback(self, message: str) -> dict[str, Any] | None:
        norm = re.sub(r"\s+", " ", message.strip().lower())
        for item in reversed(self.feedback):
            if re.sub(r"\s+", " ", item.get("user_message", "").strip().lower()) == norm:
                return item
        return None

    def _match_quick_chat(self, message: str) -> dict[str, str] | None:
        low = message.strip().lower()
        for q in QUICK_CHATS:
            for pat in q["patterns"]:
                if re.search(rf"(^|\W){re.escape(pat.lower())}($|\W)", low) or low == pat.lower():
                    return q
        return None

    def _format_output(self, ccp: str, output_script: str, meaning_en: str = "", meaning_bn: str = "") -> dict[str, str]:
        scripts = to_all_scripts(ccp)
        if output_script == "chakma":
            primary = scripts["chakma"]
        elif output_script == "bangla":
            primary = scripts["bangla"]
        elif output_script == "roman":
            primary = scripts["roman"]
        else:
            primary = scripts["chakma"]
        return {
            "primary": primary,
            "chakma": scripts["chakma"],
            "bangla": scripts["bangla"],
            "roman": scripts["roman"],
            "en": meaning_en,
            "bn": meaning_bn,
        }

    def _sanitize_reply(self, raw_text: str, output_script: str = "auto") -> str:
        if not raw_text:
            return ""
        text = _decode_byte_tokens(raw_text)
        text = _SPECIAL_TOKEN_RE.sub("", text)
        text = text.replace("\ufffd", "")
        text = text.replace("\r\n", "\n").replace("\r", "\n").strip()

        # Strip leading role echoes such as "model\n..." or "assistant: ..."
        text = re.sub(r"^(?:(?:model|assistant|chakma\s*ai)\s*:\s*)+", "", text, flags=re.IGNORECASE)
        text = re.sub(r"^(?:(?:model|assistant)\s*\n+)+", "", text, flags=re.IGNORECASE).strip()

        # Handle SFT multi-script label blocks ("Chakma: ...\nBangla script: ...\nRomanized: ...")
        lines = text.splitlines()
        labeled: dict[str, str] = {}
        non_empty_lines = [ln for ln in lines if ln.strip()]
        for ln in non_empty_lines:
            m = _SCRIPT_LABEL_RE.match(ln)
            if m:
                key_raw = m.group(1).lower()
                val = m.group(2).strip()
                if key_raw.startswith("chakma"):
                    labeled.setdefault("chakma", val)
                elif key_raw.startswith("bangla"):
                    labeled.setdefault("bangla", val)
                elif key_raw.startswith("roman"):
                    labeled.setdefault("roman", val)

        if len(labeled) >= 2:
            if output_script in labeled and labeled[output_script]:
                text = labeled[output_script]
            else:
                for pref in ("chakma", "bangla", "roman"):
                    if labeled.get(pref):
                        text = labeled[pref]
                        break
        elif len(non_empty_lines) == 1:
            m = _SCRIPT_LABEL_RE.match(non_empty_lines[0])
            if m:
                text = m.group(2).strip()

        # Strip trailing standalone parenthetical script-echo lines (e.g. "\n(ত নাম আন খি?)" or "\n(Bangla | Roman)")
        lines = text.splitlines()
        while len(lines) >= 2:
            last = lines[-1].strip()
            m_paren = re.match(r"^\(([^()]+)\)$", last)
            if not m_paren:
                break
            inner = m_paren.group(1)
            prev_text = "\n".join(lines[:-1])
            has_indic_prev = bool(re.search(r"[\U00011100-\U0001114F\u0980-\u09FF]", prev_text))
            if "|" in inner or has_indic_prev:
                lines.pop()
            else:
                break

        text = "\n".join(lines)
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        return text

    def _build_rag_context(self, hits: list[dict[str, Any]]) -> str:
        lines = ["Reference pure Chakma vocabulary/examples from amlan107 dataset:"]
        for h in hits[:5]:
            lines.append(
                f"- EN: {h['en']} | BN: {h['bn']} | Chakma: {h['ccp']} | Bangla-script: {h['ccp_bn']} | Roman: {h['ccp_roman']}"
            )
        if self.feedback:
            lines.append("\nUser-verified pure Chakma corrections (highest priority):")
            for fb in self.feedback[-5:]:
                lines.append(
                    f"- User: {fb['user_message']} -> Pure Chakma: {fb['ccp']} ({fb['ccp_bn']} / {fb['ccp_roman']})"
                )
        return "\n".join(lines)

    def chat(
        self,
        message: str,
        mode: str = "ollama",
        output_script: str = "auto",
        history: list[dict[str, str]] | None = None,
        ollama_url: str = "http://localhost:11434",
        ollama_model: str = "chakma-ai",
        api_base: str = "",
        api_key: str = "",
        api_model: str = "",
    ) -> dict[str, Any]:
        detected = detect_script(message)
        hits = self.retrieve(message, top_k=6)

        if mode == "offline":
            return {
                "mode": "disabled",
                "detected_script": detected,
                "error": (
                    "Offline search-box mode has been removed. Use Local Ollama (`chakma-ai`) "
                    "or Cloud API (e.g. Groq Meta Llama 3.3 70B) for real AI chat."
                ),
                "references": hits[:4],
            }

        # Build RAG-augmented messages for LLM modes (Ollama / OpenAI-compatible)
        rag_context = self._build_rag_context(hits)
        script_instruction = {
            "auto": "Reply naturally and concisely in pure Chakma without script labels or parenthetical transliterations.",
            "clean": "Reply naturally and concisely in pure Chakma without script labels or parenthetical transliterations.",
            "all": "Reply naturally and concisely in pure Chakma without script labels or parenthetical transliterations.",
            "chakma": "Reply concisely in original Chakma Unicode script (𑄌𑄋𑄴𑄟) only, with no labels.",
            "bangla": "Reply concisely in Bangla-script Chakma only, with no labels.",
            "roman": "Reply concisely in Romanized Chakma only, with no labels.",
        }.get(output_script, "Reply naturally and concisely without script labels.")

        messages = [
            {"role": "system", "content": f"{SYSTEM_PROMPT}\n{script_instruction}\n\n{rag_context}"}
        ]
        for turn in (history or [])[-6:]:
            if turn.get("role") in ("user", "assistant") and turn.get("content"):
                messages.append({"role": turn["role"], "content": turn["content"]})
        messages.append({"role": "user", "content": message})

        # 2. Local Ollama Mode
        if mode == "ollama":
            try:
                resp = requests.post(
                    f"{ollama_url.rstrip('/')}/api/chat",
                    json={
                        "model": ollama_model,
                        "messages": messages,
                        "stream": False,
                        "options": {"stop": OLLAMA_STOP_TOKENS},
                    },
                    timeout=90,
                )
                resp.raise_for_status()
                raw_text = resp.json()["message"]["content"]
                clean_text = self._sanitize_reply(raw_text, output_script)
                return {
                    "mode": f"ollama ({ollama_model} + amlan107 RAG)",
                    "detected_script": detected,
                    "reply": {"primary": clean_text},
                    "references": hits[:4],
                }
            except Exception as exc:
                return {
                    "mode": "ollama (connection error)",
                    "detected_script": detected,
                    "error": (
                        f"Could not reach Ollama at {ollama_url} with model '{ollama_model}'. "
                        f"Make sure Ollama is running (`ollama serve`) and the model exists. Details: {exc}"
                    ),
                    "references": hits[:4],
                }

        # 3. OpenAI-Compatible API Mode
        if mode == "openai":
            if not api_base or not api_model:
                return {
                    "mode": "api (missing config)",
                    "detected_script": detected,
                    "error": "Please set API Base URL and Model Name in Settings.",
                    "references": hits[:4],
                }
            try:
                headers = {"Content-Type": "application/json"}
                if api_key:
                    headers["Authorization"] = f"Bearer {api_key}"
                resp = requests.post(
                    f"{api_base.rstrip('/')}/chat/completions",
                    headers=headers,
                    json={"model": api_model, "messages": messages, "temperature": 0.4},
                    timeout=60,
                )
                resp.raise_for_status()
                raw_text = resp.json()["choices"][0]["message"]["content"]
                clean_text = self._sanitize_reply(raw_text, output_script)
                return {
                    "mode": f"api ({api_model} + amlan107 RAG)",
                    "detected_script": detected,
                    "reply": {"primary": clean_text},
                    "references": hits[:4],
                }
            except Exception as exc:
                return {
                    "mode": "api (error)",
                    "detected_script": detected,
                    "error": f"API call failed: {exc}",
                    "references": hits[:4],
                }

        return {"error": f"Unknown mode: {mode}"}
