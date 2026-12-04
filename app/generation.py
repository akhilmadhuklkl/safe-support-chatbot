from __future__ import annotations

from app.config import Settings
from app.retrieval import SearchResult


class ResponseGenerator:
    def __init__(self, settings: Settings):
        self.settings = settings

    def generate(self, question: str, source: SearchResult) -> str:
        if not self.settings.openai_api_key:
            return self._offline_answer(source)

        from openai import OpenAI

        client = OpenAI(api_key=self.settings.openai_api_key)
        response = client.responses.create(
            model=self.settings.openai_model,
            input=[
                {
                    "role": "system",
                    "content": "Answer only from the supplied support article. Do not invent details. Include the exact article title in the answer.",
                },
                {
                    "role": "user",
                    "content": f"Question: {question}\n\nArticle title: {source.title}\nArticle content:\n{source.content}",
                },
            ],
        )
        return response.output_text.strip()

    @staticmethod
    def _offline_answer(source: SearchResult) -> str:
        return f"According to the {source.title} help article:\n\n{source.content}"
