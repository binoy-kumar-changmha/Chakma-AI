"""
Prepare `amlan107/chakma-nmt-complete-dataset` + custom user corrections into:
  1. `data/processed/amlan_multiscript.jsonl` — unified multi-script corpus for the Phase 1 chatbot
  2. `data/training/train.jsonl` & `val.jsonl` — ChatML / OpenAI messages format for LLM fine-tuning (Unsloth / Colab)
  3. `data/training/dpo_pairs.jsonl` — Bangla-mixed (rejected) vs Pure Chakma (chosen) pairs collected via UI feedback
"""

from __future__ import annotations

import json
import random
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps" / "api" / "src"))

from chakma_api.services.transliterator import chakma_to_bangla, chakma_to_roman, to_all_scripts

RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"
TRAIN_DIR = ROOT / "data" / "training"
FEEDBACK_PATH = ROOT / "data" / "custom_feedback.jsonl"

PROC_DIR.mkdir(parents=True, exist_ok=True)
TRAIN_DIR.mkdir(parents=True, exist_ok=True)

SYSTEM_PROMPT = (
    "You are Chakma AI, a helpful assistant fluent in pure Chakma (Changma / ccp). "
    "You understand and respond in original Chakma Unicode script (𑄌𑄋𑄴𑄟), Bangla-script Chakma, "
    "Romanized Chakma, Bangla, and English. Always use authentic, natural Chakma vocabulary "
    "and grammar instead of drifting into Standard Bangla."
)

# Small curated conversational seed set (expandable via the UI "Fix / Teach Pure Chakma" button!)
SEED_CONVERSATIONS = [
    {
        "user": "Jujju! Kene asos?",
        "ccp": "𑄎𑄪𑄎𑄪! 𑄟𑄪𑄃𑄨 𑄉𑄧𑄟𑄴 𑄃𑄉𑄧𑄁। 𑄖𑄪𑄃𑄨 𑄇𑄬𑄚𑄬 𑄃𑄌𑄧𑄌𑄴?",
        "en": "Hello! I am doing well. How are you?",
    },
    {
        "user": "Tui kene asos?",
        "ccp": "𑄟𑄪𑄃𑄨 𑄉𑄧𑄟𑄴 𑄃𑄉𑄧𑄁। 𑄖𑄪𑄃𑄨 𑄇𑄬𑄚𑄬 𑄃𑄌𑄧𑄌𑄴?",
        "en": "I am doing well. How are you?",
    },
    {
        "user": "Hello, how are you? Reply in Chakma.",
        "ccp": "𑄎𑄪𑄎𑄪! 𑄟𑄪𑄃𑄨 𑄉𑄧𑄟𑄴 𑄃𑄉𑄧𑄁। 𑄖𑄪𑄃𑄨 𑄇𑄬𑄚𑄬 𑄃𑄌𑄧𑄌𑄴?",
        "en": "Hello! I am well. How are you?",
    },
    {
        "user": "Tor nam ki?",
        "ccp": "𑄟𑄮𑄢𑄴 𑄚𑄟𑄴 𑄌𑄋𑄴𑄟 𑄃𑄬𑄃𑄭। 𑄖𑄮𑄢𑄴 𑄚𑄟𑄴 𑄇𑄨?",
        "en": "My name is Chakma AI. What is your name?",
    },
    {
        "user": "তুই কি গরের?",
        "ccp": "𑄟𑄪𑄃𑄨 𑄖𑄮𑄢𑄴 𑄣𑄧𑄉𑄬 𑄇𑄧𑄙 𑄇𑄮𑄢𑄧𑄁। 𑄖𑄪𑄃𑄨 𑄇𑄨 𑄉𑄧𑄢𑄧𑄢𑄴?",
        "en": "I am talking with you. What are you doing?",
    },
    {
        "user": "ভাত খেয়ছ?",
        "ccp": "𑄃𑄮, 𑄟𑄪𑄃𑄨 𑄞𑄖𑄴 𑄈𑄬𑄡𑄮𑄁। 𑄖𑄪𑄃𑄨 𑄈𑄬𑄡𑄧𑄌𑄴 𑄚?",
        "en": "Yes, I ate rice. Have you eaten?",
    },
]


def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


NOISY_SUBSTRINGS = (
    "jehovah",
    "f.c.",
    "copa del",
    "uefa",
    "fifa",
    "http://",
    "https://",
    "www.",
)

_LETTER_RE = re.compile(r"[A-Za-z\u0980-\u09FF\U00011100-\U0001114F]")


def is_noisy_row(row: dict) -> bool:
    """Return True if a row looks like Wikipedia/sports/religious/URL/punctuation junk."""
    ccp = (row.get("ccp") or "").strip()
    en = (row.get("en") or "").strip()
    bn = (row.get("bn") or "").strip()

    if len(re.sub(r"\s+", "", ccp)) < 2:
        return True

    combined_lower = f"{en} {bn} {ccp}".lower()
    if any(sub in combined_lower for sub in NOISY_SUBSTRINGS):
        return True

    # Skip rows that are mostly numbers or punctuation
    ccp_letters = _LETTER_RE.findall(ccp)
    if len(ccp_letters) < 2:
        return True
    non_space = re.sub(r"\s+", "", ccp)
    if non_space and (len(ccp_letters) / len(non_space)) < 0.35:
        return True

    return False


def enrich_row(row: dict, split: str) -> dict | None:
    ccp = (row.get("ccp") or "").strip()
    en = (row.get("en") or "").strip()
    bn = (row.get("bn") or "").strip()
    if not ccp or (not en and not bn):
        return None
    if is_noisy_row({"ccp": ccp, "en": en, "bn": bn}):
        return None
    return {
        "split": split,
        "en": en,
        "bn": bn,
        "ccp": ccp,
        "ccp_bn": chakma_to_bangla(ccp),
        "ccp_roman": chakma_to_roman(ccp),
    }


def make_chat_sample(user_text: str, assistant_text: str) -> dict:
    return {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_text},
            {"role": "assistant", "content": assistant_text},
        ]
    }


def format_multiscript_reply(row: dict) -> str:
    return (
        f"Chakma: {row['ccp']}\n"
        f"Bangla script: {row['ccp_bn']}\n"
        f"Romanized: {row['ccp_roman']}"
    )


def build_training_examples(rows: list[dict], seed: int = 42, max_vocab: int = 2500) -> list[dict]:
    rng = random.Random(seed)
    examples: list[dict] = []

    sentences = [r for r in rows if len(r["ccp"].split()) >= 2]
    vocab = [r for r in rows if len(r["ccp"].split()) == 1 and (r["bn"] or r["en"])]

    for row in sentences:
        en = row["en"]
        bn = row["bn"]
        ccp = row["ccp"]
        ccp_bn = row["ccp_bn"]
        ccp_roman = row["ccp_roman"]

        # 1. English -> Pure Chakma (rotating target script format)
        if en:
            choice = rng.random()
            if choice < 0.45:
                examples.append(
                    make_chat_sample(
                        f"Translate to pure Chakma (all scripts): {en}",
                        format_multiscript_reply(row),
                    )
                )
            elif choice < 0.75:
                examples.append(
                    make_chat_sample(
                        f"How do you say this in Chakma (original script)? {en}",
                        ccp,
                    )
                )
            else:
                examples.append(
                    make_chat_sample(
                        f"Translate to Romanized Chakma: {en}",
                        ccp_roman,
                    )
                )

        # 2. Standard Bangla -> Pure Chakma (teaches contrast against Bangla drift!)
        if bn and rng.random() < 0.65:
            if rng.random() < 0.5:
                examples.append(
                    make_chat_sample(
                        f"এটা শুদ্ধ চাকমা ভাষায় বলো (বাংলা স্ক্রিপ্টে): {bn}",
                        ccp_bn,
                    )
                )
            else:
                examples.append(
                    make_chat_sample(
                        f"Convert this Standard Bangla sentence to pure Chakma: {bn}",
                        format_multiscript_reply(row),
                    )
                )

        # 3. Chakma (any script) -> English / Bangla understanding
        if en and rng.random() < 0.55:
            src_choice = rng.choice(["ccp", "ccp_bn", "ccp_roman"])
            src_txt = row[src_choice]
            examples.append(
                make_chat_sample(
                    f"What does this Chakma sentence mean in English?\n{src_txt}",
                    f"English: {en}" + (f"\nBangla: {bn}" if bn else ""),
                )
            )

        # 4. Script conversion tasks (Chakma Unicode <-> Bangla <-> Romanized)
        if rng.random() < 0.25:
            examples.append(
                make_chat_sample(
                    f"Convert this Chakma text into Bangla script and Romanized:\n{ccp}",
                    f"Bangla script: {ccp_bn}\nRomanized: {ccp_roman}",
                )
            )

    # 5. Clean 1-word dictionary entries (capped so vocab supports sentences without drowning them)
    if len(vocab) > max_vocab:
        vocab = rng.sample(vocab, max_vocab)
    for row in vocab:
        term = row["bn"] or row["en"]
        examples.append(
            make_chat_sample(
                f"What is the Chakma word for '{term}'?",
                f"{row['ccp']} ({row['ccp_bn']} / {row['ccp_roman']})",
            )
        )

    # Add curated conversational seeds (upweighted 5x)
    for conv in SEED_CONVERSATIONS:
        scripts = to_all_scripts(conv["ccp"])
        reply = (
            f"{scripts['chakma']}\n"
            f"({scripts['bangla']} | {scripts['roman']})"
        )
        for _ in range(5):
            examples.append(make_chat_sample(conv["user"], reply))

    # Add user-corrected feedback from the UI (upweighted 8x — highest purity!)
    feedback = load_jsonl(FEEDBACK_PATH)
    dpo_pairs = []
    for item in feedback:
        prompt = (item.get("user_message") or "").strip()
        good = (item.get("corrected_chakma") or "").strip()
        bad = (item.get("original_reply") or "").strip()
        if prompt and good:
            scripts = to_all_scripts(good)
            reply = (
                f"{scripts['chakma']}\n"
                f"Bangla script: {scripts['bangla']}\n"
                f"Romanized: {scripts['roman']}"
            )
            for _ in range(8):
                examples.append(make_chat_sample(prompt, reply))
            if bad and bad != good:
                dpo_pairs.append(
                    {"prompt": prompt, "chosen": reply, "rejected": bad}
                )

    if dpo_pairs:
        dpo_path = TRAIN_DIR / "dpo_pairs.jsonl"
        with dpo_path.open("w", encoding="utf-8") as f:
            for pair in dpo_pairs:
                f.write(json.dumps(pair, ensure_ascii=False) + "\n")
        print(f"Saved {len(dpo_pairs):,} DPO preference pairs -> {dpo_path}")

    rng.shuffle(examples)
    return examples


def main() -> dict:
    parallel_raw = load_jsonl(RAW_DIR / "parallel.jsonl")
    bench_raw = load_jsonl(RAW_DIR / "benchmark.jsonl")

    if not parallel_raw:
        raise FileNotFoundError(
            f"No data found at {RAW_DIR / 'parallel.jsonl'}. Run ml/scripts/download_amlan.py first."
        )

    processed_train = [r for x in parallel_raw if (r := enrich_row(x, "parallel"))]
    processed_val = [r for x in bench_raw if (r := enrich_row(x, "benchmark"))]
    all_processed = processed_train + processed_val

    multiscript_path = PROC_DIR / "amlan_multiscript.jsonl"
    with multiscript_path.open("w", encoding="utf-8") as f:
        for r in all_processed:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    train_examples = build_training_examples(processed_train, seed=42)
    val_examples = build_training_examples(processed_val, seed=99)

    train_path = TRAIN_DIR / "train.jsonl"
    val_path = TRAIN_DIR / "val.jsonl"
    train_zip_path = TRAIN_DIR / "train.jsonl.zip"

    with train_path.open("w", encoding="utf-8") as f:
        for ex in train_examples:
            f.write(json.dumps(ex, ensure_ascii=False) + "\n")

    with val_path.open("w", encoding="utf-8") as f:
        for ex in val_examples:
            f.write(json.dumps(ex, ensure_ascii=False) + "\n")

    with zipfile.ZipFile(train_zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(train_path, arcname="train.jsonl")

    stats = {
        "raw_parallel_rows": len(parallel_raw),
        "kept_parallel_rows": len(processed_train),
        "kept_sentences": sum(1 for r in processed_train if len(r["ccp"].split()) >= 2),
        "kept_vocab_1word": sum(1 for r in processed_train if len(r["ccp"].split()) == 1),
        "multiscript_rows": len(all_processed),
        "train_chat_samples": len(train_examples),
        "val_chat_samples": len(val_examples),
        "custom_feedback_rows": len(load_jsonl(FEEDBACK_PATH)),
        "train_path": str(train_path),
        "train_zip_path": str(train_zip_path),
        "val_path": str(val_path),
    }
    print(json.dumps(stats, indent=2))
    return stats


if __name__ == "__main__":
    main()
