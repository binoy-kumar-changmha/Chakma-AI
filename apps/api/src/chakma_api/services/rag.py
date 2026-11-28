from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from chakma_api.services.transliterator import to_all_scripts


class RagIndex:
    """In-memory TF-IDF retrieval index over the processed amlan107 corpus and user feedback."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.multiscript_path = data_dir / "processed" / "amlan_multiscript.jsonl"
        self.feedback_path = data_dir / "custom_feedback.jsonl"
        self.train_path = data_dir / "training" / "train.jsonl"
        self.rows: list[dict[str, str]] = []
        self.feedback: list[dict[str, Any]] = []
        self.vectorizer: TfidfVectorizer | None = None
        self.matrix = None
        self.reload()

    def reload(self) -> None:
        self.rows = []
        if self.multiscript_path.exists():
            with self.multiscript_path.open("r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        self.rows.append(json.loads(line))

        self.feedback = []
        if self.feedback_path.exists():
            with self.feedback_path.open("r", encoding="utf-8") as f:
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
        else:
            self.vectorizer = None
            self.matrix = None

    def retrieve(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        if not self.rows or self.vectorizer is None or self.matrix is None:
            return []

        norm_q = re.sub(r"[।.?!,\s]+", " ", query.strip().lower()).strip()
        exact_hits: list[dict[str, Any]] = []
        seen_idx: set[int] = set()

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
        self.feedback_path.parent.mkdir(parents=True, exist_ok=True)
        with self.feedback_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        self.feedback.append(entry)
        return entry

    def stats(self) -> dict[str, int]:
        train_count = 0
        if self.train_path.exists():
            with self.train_path.open("r", encoding="utf-8") as f:
                train_count = sum(1 for _ in f)
        return {
            "corpus_rows": len(self.rows),
            "custom_feedback": len(self.feedback),
            "train_samples": train_count,
        }
