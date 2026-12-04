from __future__ import annotations

import json
from pathlib import Path

from app.knowledge import load_chunks


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "data" / "help_articles"
OUTPUT_FILE = ROOT / "storage" / "chunks.jsonl"


def main() -> None:
    chunks = load_chunks(SOURCE_DIR)
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_FILE.open("w", encoding="utf-8") as output:
        for chunk in chunks:
            output.write(json.dumps(chunk.__dict__, ensure_ascii=False) + "\n")
    print(f"Indexed {len(chunks)} chunks from {SOURCE_DIR}")
    print(f"Wrote local index to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
