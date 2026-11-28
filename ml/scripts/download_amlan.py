"""
Download `amlan107/chakma-nmt-complete-dataset` from Hugging Face into `data/raw/`.

Downloads all 3 splits:
  - parallel     (~15,021 trilingual en/bn/ccp rows)
  - benchmark    (~600 trilingual evaluation rows)
  - monolingual  (~150,000 Chakma sentences, optional or sampled)

Saves clean JSONL files locally so the chatbot and training data builder run offline.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pyarrow.parquet as pq
from huggingface_hub import HfApi, hf_hub_download

REPO_ID = "amlan107/chakma-nmt-complete-dataset"
ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)


def download_amlan(include_monolingual: bool = True) -> None:
    print(f"Fetching file list for {REPO_ID} from Hugging Face...")
    api = HfApi()
    files = api.list_repo_files(repo_id=REPO_ID, repo_type="dataset")
    parquet_files = [f for f in files if f.endswith(".parquet")]
    print(f"Found {len(parquet_files)} parquet files: {parquet_files}")

    splits: dict[str, list[Path]] = {"parallel": [], "benchmark": [], "monolingual": []}
    for pf in parquet_files:
        lower = pf.lower()
        target_split = None
        for key in splits:
            if key in lower:
                target_split = key
                break
        if target_split is None:
            continue
        if target_split == "monolingual" and not include_monolingual:
            continue
        print(f"Downloading {pf} ...")
        local_path = Path(
            hf_hub_download(
                repo_id=REPO_ID,
                filename=pf,
                repo_type="dataset",
                local_dir=str(RAW_DIR / "hf_cache"),
            )
        )
        splits[target_split].append(local_path)

    for split_name, paths in splits.items():
        if not paths:
            continue
        out_path = RAW_DIR / f"{split_name}.jsonl"
        count = 0
        with out_path.open("w", encoding="utf-8") as f:
            for p in sorted(paths):
                table = pq.read_table(p)
                for row in table.to_pylist():
                    cleaned = {
                        k: (v.strip() if isinstance(v, str) else v)
                        for k, v in row.items()
                    }
                    f.write(json.dumps(cleaned, ensure_ascii=False) + "\n")
                    count += 1
        print(f"Saved {count:,} rows -> {out_path}")


if __name__ == "__main__":
    inc_mono = "--no-monolingual" not in sys.argv
    download_amlan(include_monolingual=inc_mono)
