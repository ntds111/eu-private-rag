"""Demo web app: original vs screened side by side, ask box, audited reveal, audit log."""

from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from .adapters.mistral_http import ModelUnavailable, QuotaExceeded
from .bootstrap import build_pipeline
from .pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[2]
DEMO_USER = "demo-compliance-officer"  # real auth is out of scope for the demo

app = FastAPI(title="eu-private-rag")


@lru_cache
def pipeline() -> Pipeline:
    return build_pipeline()


class Question(BaseModel):
    question: str


def _ai_errors(fn):
    try:
        return fn()
    except QuotaExceeded as exc:
        raise HTTPException(429, str(exc)) from None
    except ModelUnavailable as exc:
        raise HTTPException(503, str(exc)) from None


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return (Path(__file__).parent / "static" / "index.html").read_text(encoding="utf-8")


@app.post("/api/ingest")
def ingest() -> dict:
    return _ai_errors(lambda: pipeline().ingest_folder(ROOT / "data" / "synthetic"))


@app.post("/api/ask")
def ask(q: Question) -> dict:
    return _ai_errors(lambda: pipeline().ask(q.question))


@app.get("/api/documents")
def documents() -> list[dict]:
    return pipeline().store.list_documents()


@app.get("/api/documents/{doc_id}")
def document(doc_id: str) -> dict:
    doc = pipeline().store.get_screened(doc_id)
    if doc is None:
        raise HTTPException(404, "unknown document")
    return doc


@app.get("/api/documents/{doc_id}/raw")
def raw(doc_id: str) -> dict:
    try:
        return {"text": pipeline().raw_original(doc_id, DEMO_USER)}
    except KeyError:
        raise HTTPException(404, "unknown document") from None


@app.post("/api/reveal/{span_id}")
def reveal(span_id: str) -> dict:
    try:
        return pipeline().reveal(span_id, DEMO_USER)
    except KeyError:
        raise HTTPException(404, "unknown span") from None


@app.get("/api/status")
def status() -> dict:
    p = pipeline()
    return {"counts": p.store.counts(), "audit": p.store.recent_audit(),
            "embedder": p.embedder.name, "model": p.answerer.name}
