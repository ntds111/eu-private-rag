"""Use-case test with fakes: the AI side never receives an original secret."""

from pathlib import Path

from eu_private_rag.pipeline import Pipeline


class RecordingEmbedder:
    dim, name = 3, "fake"

    def __init__(self):
        self.seen: list[str] = []

    def embed(self, texts):
        self.seen += texts
        return [[1.0, 0.0, 0.0] for _ in texts]


class RecordingAnswerer:
    name = "fake"

    def __init__(self):
        self.seen: list[str] = []

    def answer(self, question, chunks):
        self.seen += [question] + [c["text"] for c in chunks]
        return "ok"


class PlainCipher:
    def encrypt(self, s): return "enc:" + s
    def decrypt(self, s): return s.removeprefix("enc:")


class MemoryStore:
    last_retrieval = "memory"

    def __init__(self):
        self.chunks, self.vault, self.raw, self.audits = [], {}, {}, []
        self.screened_titles = []
    def reset(self): self.__init__()
    def save_raw(self, doc_id, title, body): self.raw[doc_id] = {"title": title, "body_encrypted": body}
    def save_vault_entry(self, span_id, doc_id, category, enc): self.vault[span_id] = {"doc_id": doc_id, "category": category, "original_encrypted": enc}
    def save_screened(self, doc_id, title, *args): self.screened_titles.append(title)
    def save_chunks(self, chunks): self.chunks += chunks
    def audit(self, action, **fields): self.audits.append({"action": action, **fields})
    def get_vault_entry(self, span_id): return self.vault.get(span_id)
    def get_raw(self, doc_id): return self.raw.get(doc_id)
    def search(self, q, k): return [{**c, "score": 1.0} for c in self.chunks[:k]]


def test_ai_never_sees_secrets_and_audit_has_no_originals():
    emb, ans, store = RecordingEmbedder(), RecordingAnswerer(), MemoryStore()
    p = Pipeline(emb, ans, PlainCipher(), store)
    p.ingest_document("d1", "# Call with Nordstahl AG\n\nNordstahl AG raises the price to €812 per tonne on 3 March. "
                            "We discussed the acquisition of a rival.")
    p.ask("What did Nordstahl AG say about prices?")
    seen = " ".join(emb.seen + ans.seen)
    for secret in ("Nordstahl", "€812", "3 March", "acquisition"):
        assert secret not in seen
    assert "Nordstahl" not in str(store.audits)
    span_id = next(iter(store.vault))
    assert p.reveal(span_id, "tester")["original"] in ("Nordstahl AG", "€812 per tonne", "on 3 March")
    assert store.audits[-1]["action"] == "reveal"


def test_document_ids_are_opaque(tmp_path):
    (tmp_path / "01-call-nordstahl.md").write_text("# Call\n\nNordstahl AG raised prices.", encoding="utf-8")
    store = MemoryStore()
    Pipeline(RecordingEmbedder(), RecordingAnswerer(), PlainCipher(), store).ingest_folder(tmp_path)
    assert [c["doc_id"] for c in store.chunks] == ["doc-01"]


def test_titles_are_screened_everywhere():
    store = MemoryStore()
    Pipeline(RecordingEmbedder(), RecordingAnswerer(), PlainCipher(), store).ingest_document(
        "d1", "# Supplier call with Nordstahl AG, 14 January\n\nNordstahl AG raises the price.")
    stored = [r["title"] for r in store.raw.values()] + store.screened_titles + [c["title"] for c in store.chunks]
    assert stored
    for title in stored:
        assert "Nordstahl" not in title and "14 January" not in title
    assert all("Nordstahl" not in c["text"] and "14 January" not in c["text"] for c in store.chunks)


def test_synthetic_titles_leak_no_names():
    store = MemoryStore()
    p = Pipeline(RecordingEmbedder(), RecordingAnswerer(), PlainCipher(), store)
    files = sorted((Path(__file__).parent.parent / "data" / "synthetic").glob("*.md"))
    assert files
    for i, f in enumerate(files):
        p.ingest_document(f"d{i}", f.read_text(encoding="utf-8"))
    for title in store.screened_titles:
        for secret in ("Nordstahl", "Rheinguss", "Kessler", "Brandt", "Falcon", "Kestrel"):
            assert secret not in title, (secret, title)
