"""The one place for model IDs, thresholds and settings (AGENTS.md rule 6)."""

import os
from dataclasses import dataclass

# Mistral model IDs. Verify against docs.mistral.ai and record in docs/models.md.
MISTRAL_CHAT_MODEL = "mistral-small-latest"
MISTRAL_CHAT_FALLBACK_MODEL = "mistral-medium-latest"
MISTRAL_EMBED_MODEL = "mistral-embed"
MISTRAL_EMBED_DIM = 1024
MISTRAL_BASE_URL = "https://api.mistral.ai/v1"

TOP_K = 4
VECTOR_INDEX_NAME = "chunks_vector"


class ConfigError(RuntimeError):
    pass


@dataclass(frozen=True)
class Settings:
    mongodb_uri: str
    mongodb_db: str
    mistral_api_key: str
    vault_key: str

    def missing(self) -> list[str]:
        return [name for name, value in (("MONGODB_URI", self.mongodb_uri), ("MISTRAL_API_KEY", self.mistral_api_key),
                                         ("VAULT_KEY", self.vault_key)) if not value]


def load_settings() -> Settings:
    return Settings(
        mongodb_uri=os.environ.get("MONGODB_URI", ""),
        mongodb_db=os.environ.get("MONGODB_DB", "eu_private_rag"),
        mistral_api_key=os.environ.get("MISTRAL_API_KEY", ""),
        vault_key=os.environ.get("VAULT_KEY", ""),
    )
