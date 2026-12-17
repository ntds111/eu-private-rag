"""Answer model: Mistral chat (EU). It only ever receives screened text."""

import httpx

from ..config import MISTRAL_BASE_URL, MISTRAL_CHAT_FALLBACK_MODEL, MISTRAL_CHAT_MODEL
from .mistral_http import ModelUnavailable, post_with_retry

SYSTEM_PROMPT = (
    "You answer questions for employees of Acme Maschinenbau GmbH using ONLY the context excerpts provided. "
    "Some details were generalised (e.g. 'a confidential price', 'an unreleased product', 'Q1') or withheld "
    "('[withheld: ...]') by a privacy filter. Never guess or reconstruct the hidden values. "
    "Cite sources as [doc-id]. If information was withheld, say briefly that some content was withheld. "
    "Answer in 3-6 sentences."
)


def _context_block(chunks: list[dict]) -> str:
    return "\n\n".join(f"[{c['doc_id']}] {c['text']}" for c in chunks)


class MistralAnswerer:
    name = f"Mistral {MISTRAL_CHAT_MODEL}"

    def __init__(self, api_key: str) -> None:
        self._client = httpx.Client(base_url=MISTRAL_BASE_URL, timeout=60,
                                    headers={"Authorization": f"Bearer {api_key}"})

    def answer(self, question: str, chunks: list[dict]) -> str:
        """Retries overload on the primary model, then falls back once to the second model."""
        try:
            return self._answer(MISTRAL_CHAT_MODEL, question, chunks)
        except ModelUnavailable as exc:
            if "rejected the API key" in str(exc):
                raise
            self.name = f"Mistral {MISTRAL_CHAT_FALLBACK_MODEL} (fallback)"
            return self._answer(MISTRAL_CHAT_FALLBACK_MODEL, question, chunks)

    def _answer(self, model: str, question: str, chunks: list[dict]) -> str:
        data = post_with_retry(self._client, "/chat/completions", {
            "model": model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Context:\n{_context_block(chunks)}\n\nQuestion: {question}"},
            ],
        })
        return data["choices"][0]["message"]["content"]
