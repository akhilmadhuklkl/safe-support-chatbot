from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from app.knowledge import ArticleChunk, load_chunks


TOKEN = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True)
class SearchResult:
    content: str
    title: str
    url: str | None
    category: str | None
    section: str | None
    score: float


def _tokens(text: str) -> list[str]:
    return TOKEN.findall(text.lower())


class KeywordRetriever:
    """Small offline retriever used for local development and deterministic tests."""

    def __init__(self, chunks: list[ArticleChunk]):
        self._chunks = chunks
        self._document_frequency = Counter(
            token for chunk in chunks for token in set(_tokens(chunk.content))
        )

    def search(self, query: str, limit: int = 4) -> list[SearchResult]:
        query_tokens = set(_tokens(query))
        if not query_tokens:
            return []

        scored: list[tuple[float, ArticleChunk]] = []
        total = max(len(self._chunks), 1)
        for chunk in self._chunks:
            if len(chunk.content) < 40 and chunk.section == chunk.title:
                continue
            chunk_tokens = set(_tokens(f"{chunk.title} {chunk.section or ''} {chunk.content}"))
            overlap = query_tokens & chunk_tokens
            if not overlap:
                continue
            score = sum(
                math.log((total + 1) / (self._document_frequency[token] + 1))
                for token in overlap
            )
            score /= max(len(query_tokens), 1)
            scored.append((score, chunk))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [
            SearchResult(
                content=chunk.content,
                title=chunk.title,
                url=chunk.url,
                category=chunk.category,
                section=chunk.section,
                score=round(score, 4),
            )
            for score, chunk in scored[:limit]
        ]


class ChromaRetriever:
    """ChromaDB-backed retriever, enabled by the optional `rag` dependencies."""

    def __init__(self, persist_directory: str | Path, collection_name: str = "help_articles"):
        try:
            import chromadb
        except ImportError as error:
            raise RuntimeError(
                "ChromaDB is not installed. Run `pip install -e \".[rag]\"`."
            ) from error

        self._client = chromadb.PersistentClient(path=str(persist_directory))
        self._collection = self._client.get_or_create_collection(name=collection_name)

    def upsert(self, chunks: list[ArticleChunk]) -> None:
        if not chunks:
            return
        self._collection.upsert(
            ids=[f"{chunk.source_path}:{chunk.chunk_index}" for chunk in chunks],
            documents=[chunk.content for chunk in chunks],
            metadatas=[
                {
                    "title": chunk.title,
                    "url": chunk.url or "",
                    "category": chunk.category or "",
                    "section": chunk.section or "",
                    "source_path": chunk.source_path,
                    "chunk_index": chunk.chunk_index,
                }
                for chunk in chunks
            ],
        )

    def search(self, query: str, limit: int = 4) -> list[SearchResult]:
        result = self._collection.query(query_texts=[query], n_results=limit)
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]
        return [
            SearchResult(
                content=document,
                title=metadata.get("title", "Unknown article"),
                url=metadata.get("url") or None,
                category=metadata.get("category") or None,
                section=metadata.get("section") or None,
                score=round(1 / (1 + distance), 4),
            )
            for document, metadata, distance in zip(documents, metadatas, distances)
        ]


def build_offline_retriever(source_directory: Path) -> KeywordRetriever:
    return KeywordRetriever(load_chunks(source_directory))
