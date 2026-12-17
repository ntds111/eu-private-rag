"""Composition root: the only place that wires real adapters into the pipeline."""

from .adapters.answerers import MistralAnswerer
from .adapters.crypto import FernetCipher
from .adapters.embedders import MistralEmbedder
from .adapters.mongo_store import MongoStore
from .config import ConfigError, load_settings
from .pipeline import Pipeline


def build_store() -> MongoStore:
    settings = load_settings()
    if not settings.mongodb_uri:
        raise ConfigError("Missing in .env: MONGODB_URI")
    return MongoStore(settings.mongodb_uri, settings.mongodb_db, MistralEmbedder.dim)


def build_pipeline() -> Pipeline:
    settings = load_settings()
    missing = settings.missing()
    if missing:
        raise ConfigError(f"Missing in .env: {', '.join(missing)} (see .env.example)")
    return Pipeline(
        embedder=MistralEmbedder(settings.mistral_api_key),
        answerer=MistralAnswerer(settings.mistral_api_key),
        cipher=FernetCipher(settings.vault_key),
        store=MongoStore(settings.mongodb_uri, settings.mongodb_db, MistralEmbedder.dim),
    )
