from pathlib import Path

from app.knowledge import load_chunks
from app.retrieval import ChromaRetriever


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "data" / "help_articles"
CHROMA_DIR = ROOT / "storage" / "chroma"


def main() -> None:
    chunks = load_chunks(SOURCE_DIR)
    retriever = ChromaRetriever(CHROMA_DIR)
    retriever.upsert(chunks)
    print(f"Indexed {len(chunks)} chunks into ChromaDB at {CHROMA_DIR}")


if __name__ == "__main__":
    main()
