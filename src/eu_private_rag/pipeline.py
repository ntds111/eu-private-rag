"""Use cases: ingest -> screen -> vault -> chunk -> embed -> index; ask; reveal. Our own RAG pipeline, no framework."""

import uuid
from dataclasses import asdict
from pathlib import Path

from .config import TOP_K
from .domain.screening import screen
from .ports import AnswerModel, Cipher, Embedder, Store


def _chunks(text: str, max_chars: int = 700) -> list[str]:
    """Paragraph chunks, merged up to max_chars so short paragraphs keep context."""
    out, current = [], ""
    for para in [p.strip() for p in text.split("\n\n") if p.strip()]:
        if current and len(current) + len(para) > max_chars:
            out.append(current)
            current = para
        else:
            current = f"{current}\n\n{para}" if current else para
    if current:
        out.append(current)
    return out


class Pipeline:
    """Use cases. Invariant: only screened text is ever passed to the embedder or the answer model."""

    def __init__(self, embedder: Embedder, answerer: AnswerModel, cipher: Cipher, store: Store) -> None:
        self.embedder, self.answerer, self.cipher, self.store = embedder, answerer, cipher, store

    # --- ingest ---
    def ingest_folder(self, folder: Path) -> dict:
        self.store.reset()
        stats = {"documents": 0, "generalised": 0, "withheld": 0, "chunks": 0}
        for number, path in enumerate(sorted(folder.glob("*.md")), start=1):
            # Opaque IDs: file names can contain secrets, and IDs are sent to the model as citations.
            result = self.ingest_document(f"doc-{number:02d}", path.read_text(encoding="utf-8"))
            for key in ("generalised", "withheld", "chunks"):
                stats[key] += result[key]
            stats["documents"] += 1
        self.store.audit("ingest_run", **stats)
        return stats

    def ingest_document(self, doc_id: str, text: str) -> dict:
        raw_title = text.splitlines()[0].lstrip("# ").strip()
        title = screen(raw_title).safe_text  # titles are stored and shown in the UI: never keep the original
        self.store.save_raw(doc_id, title, self.cipher.encrypt(text))
        screened = screen(text)

        segments = []
        for seg in screened.segments:
            entry = {k: v for k, v in asdict(seg).items() if k != "original"}
            if seg.kind == "generalised":
                span_id = uuid.uuid4().hex[:12]
                self.store.save_vault_entry(span_id, doc_id, seg.category, self.cipher.encrypt(seg.original))
                entry["span_id"] = span_id
            segments.append(entry)
        self.store.save_screened(doc_id, title, segments, screened.withheld_count)

        texts = _chunks(screened.safe_text)
        vectors = self.embedder.embed(texts) if texts else []
        self.store.save_chunks([{"doc_id": doc_id, "title": title, "text": t, "embedding": v}
                                for t, v in zip(texts, vectors)])
        self.store.audit("screen_document", doc_id=doc_id, generalised=len(screened.originals),
                         withheld=screened.withheld_count)
        return {"generalised": len(screened.originals), "withheld": screened.withheld_count, "chunks": len(texts)}

    # --- ask ---
    def ask(self, question: str) -> dict:
        screened_q = screen(question)
        safe_question = screened_q.safe_text
        [qvec] = self.embedder.embed([safe_question])
        hits = self.store.search(qvec, TOP_K)
        chunks = [{"doc_id": h["doc_id"], "title": h["title"], "text": h["text"], "score": round(h["score"], 3)}
                  for h in hits]
        answer = self.answerer.answer(safe_question, chunks)
        withheld = sum(1 for c in chunks if "[withheld" in c["text"])
        self.store.audit("ask", question_generalised=len(screened_q.originals),
                         sources=[c["doc_id"] for c in chunks], retrieval=self.store.last_retrieval)
        return {"question_sent": safe_question, "answer": answer, "sources": chunks,
                "withheld_in_sources": withheld, "retrieval": self.store.last_retrieval,
                "embedder": self.embedder.name, "model": self.answerer.name}

    # --- reveal ---
    def reveal(self, span_id: str, user: str) -> dict:
        entry = self.store.get_vault_entry(span_id)
        if entry is None:
            raise KeyError(span_id)
        self.store.audit("reveal", span_id=span_id, doc_id=entry["doc_id"], category=entry["category"], user=user)
        return {"span_id": span_id, "category": entry["category"],
                "original": self.cipher.decrypt(entry["original_encrypted"])}

    def raw_original(self, doc_id: str, user: str) -> str:
        raw = self.store.get_raw(doc_id)
        if raw is None:
            raise KeyError(doc_id)
        self.store.audit("view_raw", doc_id=doc_id, user=user)
        return self.cipher.decrypt(raw["body_encrypted"])
