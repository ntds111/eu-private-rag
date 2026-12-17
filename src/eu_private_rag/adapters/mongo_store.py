"""MongoDB Atlas adapter: raw_documents (encrypted), secret_vault (encrypted), screened_documents, chunks, audit_log."""

import time
from datetime import datetime, timezone

import certifi
from pymongo import MongoClient
from pymongo.errors import CollectionInvalid
from pymongo.operations import SearchIndexModel

from ..config import VECTOR_INDEX_NAME


def _now() -> datetime:
    return datetime.now(timezone.utc)


class MongoStore:
    def __init__(self, uri: str, db_name: str, embed_dim: int) -> None:
        kwargs = {"serverSelectionTimeoutMS": 10000, "appname": "eu-private-rag"}
        if uri.startswith("mongodb+srv://") or "tls=true" in uri:
            kwargs["tlsCAFile"] = certifi.where()
        self.client = MongoClient(uri, **kwargs)
        self.db = self.client[db_name]
        self.embed_dim = embed_dim
        self.index_name = VECTOR_INDEX_NAME
        self.last_retrieval = "Atlas $vectorSearch"

    # --- lifecycle ---
    def reset(self) -> None:
        for name in ("raw_documents", "secret_vault", "screened_documents", "chunks", "audit_log"):
            self.db[name].delete_many({})

    def ensure_vector_index(self, timeout_s: int = 180) -> str:
        """Create the collection and the Atlas Vector Search index, then wait until it is queryable."""
        try:
            self.db.create_collection("chunks")
        except CollectionInvalid:
            pass
        existing = {i["name"]: i for i in self.db.chunks.list_search_indexes()}
        if self.index_name not in existing:
            self.db.chunks.create_search_index(SearchIndexModel(
                name=self.index_name, type="vectorSearch",
                definition={"fields": [{"type": "vector", "path": "embedding",
                                        "numDimensions": self.embed_dim, "similarity": "cosine"}]}))
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            info = next(iter(self.db.chunks.list_search_indexes(self.index_name)), {})
            if info.get("queryable"):
                return f"{self.index_name}: READY ({info.get('status', 'queryable')})"
            time.sleep(5)
        raise TimeoutError(f"Vector index {self.index_name} not queryable after {timeout_s}s; check the Atlas UI.")

    # --- writes ---
    def save_raw(self, doc_id: str, title: str, encrypted_body: str) -> None:
        self.db.raw_documents.replace_one({"_id": doc_id},
                                          {"_id": doc_id, "title": title, "body_encrypted": encrypted_body,
                                           "ingested_at": _now()}, upsert=True)

    def save_vault_entry(self, span_id: str, doc_id: str, category: str, encrypted_original: str) -> None:
        self.db.secret_vault.replace_one({"_id": span_id},
                                         {"_id": span_id, "doc_id": doc_id, "category": category,
                                          "original_encrypted": encrypted_original}, upsert=True)

    def save_screened(self, doc_id: str, title: str, segments: list[dict], withheld: int) -> None:
        self.db.screened_documents.replace_one({"_id": doc_id},
                                               {"_id": doc_id, "title": title, "segments": segments,
                                                "withheld_count": withheld}, upsert=True)

    def save_chunks(self, chunks: list[dict]) -> None:
        if chunks:
            self.db.chunks.insert_many(chunks)

    def audit(self, action: str, **fields) -> None:
        # IDs, categories and counts only. Never original span text.
        self.db.audit_log.insert_one({"action": action, "at": _now(), **fields})

    # --- reads ---
    def list_documents(self) -> list[dict]:
        return list(self.db.screened_documents.find({}, {"title": 1, "withheld_count": 1}).sort("_id", 1))

    def get_screened(self, doc_id: str) -> dict | None:
        return self.db.screened_documents.find_one({"_id": doc_id})

    def get_raw(self, doc_id: str) -> dict | None:
        return self.db.raw_documents.find_one({"_id": doc_id})

    def get_vault_entry(self, span_id: str) -> dict | None:
        return self.db.secret_vault.find_one({"_id": span_id})

    def recent_audit(self, limit: int = 15) -> list[dict]:
        return list(self.db.audit_log.find({}, {"_id": 0}).sort("at", -1).limit(limit))

    def counts(self) -> dict:
        return {n: self.db[n].count_documents({}) for n in
                ("raw_documents", "secret_vault", "screened_documents", "chunks", "audit_log")}

    def search(self, query_vector: list[float], k: int) -> list[dict]:
        return list(self.db.chunks.aggregate([
            {"$vectorSearch": {"index": self.index_name, "path": "embedding", "queryVector": query_vector,
                               "numCandidates": 100, "limit": k}},
            {"$project": {"embedding": 0, "score": {"$meta": "vectorSearchScore"}}},
        ]))
