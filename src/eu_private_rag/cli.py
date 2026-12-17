"""CLI: setup-index | ingest | ask "question" | reveal <span_id>. Never prints keys or the connection string."""

import json
import sys
from pathlib import Path

from .bootstrap import build_pipeline, build_store
from .config import ConfigError

ROOT = Path(__file__).resolve().parents[2]
CLI_USER = "cli-demo-user"
USAGE = 'usage: eu-private-rag setup-index | ingest | ask "question" | reveal <span_id>'


def main() -> None:
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        if command == "setup-index":
            print(build_store().ensure_vector_index())
        elif command == "ingest":
            print(json.dumps(build_pipeline().ingest_folder(ROOT / "data" / "synthetic"), indent=2))
        elif command == "ask":
            result = build_pipeline().ask(" ".join(sys.argv[2:]))
            print(f"Sent to {result['model']}: {result['question_sent']}\nRetrieval: {result['retrieval']}\n")
            print(result["answer"])
            print("\nSources:", ", ".join(f"{s['doc_id']} ({s['score']})" for s in result["sources"]))
        elif command == "reveal" and len(sys.argv) == 3:
            print(json.dumps(build_pipeline().reveal(sys.argv[2], CLI_USER), indent=2))
        else:
            raise SystemExit(USAGE)
    except ConfigError as exc:
        raise SystemExit(str(exc)) from None
