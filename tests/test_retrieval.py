from pathlib import Path

from app.retrieval import KeywordRetriever, build_offline_retriever


DATA_DIR = Path(__file__).parents[1] / "data" / "help_articles"


def test_keyword_retriever_returns_relevant_source() -> None:
    retriever = build_offline_retriever(DATA_DIR)

    results = retriever.search("I forgot my password")

    assert results
    assert results[0].title == "Password Reset"
    assert results[0].url == "https://support.example.com/account/password-reset"


def test_keyword_retriever_returns_empty_for_empty_query() -> None:
    retriever = KeywordRetriever([])

    assert retriever.search("   ") == []
