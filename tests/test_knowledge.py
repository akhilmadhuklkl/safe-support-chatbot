from pathlib import Path

from app.knowledge import chunk_article, load_chunks, parse_article


DATA_DIR = Path(__file__).parents[1] / "data" / "help_articles"


def test_parse_article_reads_metadata_and_body() -> None:
    path = DATA_DIR / "account" / "password-reset.md"

    metadata, body = parse_article(path)

    assert metadata["title"] == "Password Reset"
    assert metadata["category"] == "account"
    assert "Forgot password?" in body


def test_chunks_preserve_source_metadata_and_sections() -> None:
    path = DATA_DIR / "billing" / "refunds.md"

    chunks = chunk_article(path, max_chars=300)

    assert len(chunks) >= 2
    assert all(chunk.title == "Refunds and Cancellations" for chunk in chunks)
    assert all(chunk.url == "https://support.example.com/billing/refunds" for chunk in chunks)
    assert {chunk.section for chunk in chunks} >= {"Refund eligibility", "Cancel a subscription"}


def test_load_chunks_reads_all_markdown_articles() -> None:
    chunks = load_chunks(DATA_DIR)

    assert len(chunks) >= 4
    assert {chunk.category for chunk in chunks} == {"account", "billing"}
