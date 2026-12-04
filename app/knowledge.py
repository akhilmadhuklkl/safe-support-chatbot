from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ArticleChunk:
    content: str
    title: str
    url: str | None
    category: str | None
    section: str | None
    source_path: str
    chunk_index: int


FRONT_MATTER = re.compile(r"^---\s*\n(?P<meta>.*?)\n---\s*\n(?P<body>.*)$", re.DOTALL)
META_LINE = re.compile(r"^(?P<key>[A-Za-z_]+):\s*(?P<value>.*)$")
HEADING = re.compile(r"^(?P<hashes>#{1,6})\s+(?P<title>.+?)\s*$")


def parse_article(path: Path) -> tuple[dict[str, str], str]:
    text = path.read_text(encoding="utf-8")
    match = FRONT_MATTER.match(text)
    if not match:
        return {}, text.strip()

    metadata: dict[str, str] = {}
    for line in match.group("meta").splitlines():
        item = META_LINE.match(line.strip())
        if item:
            metadata[item.group("key")] = item.group("value").strip()
    return metadata, match.group("body").strip()


def chunk_article(path: Path, max_chars: int = 900) -> list[ArticleChunk]:
    metadata, body = parse_article(path)
    title = metadata.get("title", path.stem.replace("-", " ").title())
    sections: list[tuple[str | None, list[str]]] = []
    current_section: str | None = None
    current_lines: list[str] = []

    for line in body.splitlines():
        heading = HEADING.match(line)
        if heading and len(heading.group("hashes")) <= 2:
            if current_lines:
                sections.append((current_section, current_lines))
            current_section = heading.group("title")
            current_lines = [line]
        else:
            current_lines.append(line)
    if current_lines:
        sections.append((current_section, current_lines))

    chunks: list[ArticleChunk] = []
    for section, lines in sections:
        text = "\n".join(lines).strip()
        if not text:
            continue
        paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
        buffer = ""
        for paragraph in paragraphs:
            candidate = f"{buffer}\n\n{paragraph}".strip() if buffer else paragraph
            if buffer and len(candidate) > max_chars:
                chunks.append(_make_chunk(buffer, metadata, title, section, path, len(chunks)))
                buffer = paragraph
            else:
                buffer = candidate
        if buffer:
            chunks.append(_make_chunk(buffer, metadata, title, section, path, len(chunks)))
    return chunks


def _make_chunk(
    content: str,
    metadata: dict[str, str],
    title: str,
    section: str | None,
    path: Path,
    index: int,
) -> ArticleChunk:
    return ArticleChunk(
        content=content,
        title=title,
        url=metadata.get("url"),
        category=metadata.get("category"),
        section=section,
        source_path=path.as_posix(),
        chunk_index=index,
    )


def load_chunks(directory: Path, max_chars: int = 900) -> list[ArticleChunk]:
    chunks: list[ArticleChunk] = []
    for path in sorted(directory.rglob("*.md")):
        chunks.extend(chunk_article(path, max_chars=max_chars))
    return chunks
