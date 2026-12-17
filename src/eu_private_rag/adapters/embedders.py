"""Embedding adapter: Mistral API (EU)."""

import httpx

from ..config import MISTRAL_BASE_URL, MISTRAL_EMBED_DIM, MISTRAL_EMBED_MODEL
from .mistral_http import post_with_retry


class MistralEmbedder:
    dim = MISTRAL_EMBED_DIM
    name = f"Mistral {MISTRAL_EMBED_MODEL}"

    def __init__(self, api_key: str) -> None:
        self._client = httpx.Client(base_url=MISTRAL_BASE_URL, timeout=30,
                                    headers={"Authorization": f"Bearer {api_key}"})

    def embed(self, texts: list[str]) -> list[list[float]]:
        data = post_with_retry(self._client, "/embeddings", {"model": MISTRAL_EMBED_MODEL, "input": texts})
        return [item["embedding"] for item in data["data"]]
