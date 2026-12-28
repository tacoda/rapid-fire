"""RAG pipeline: index documents, then let the agent search them.

Demonstrates: document → fp (chunk) → state (store) → harness (query).

Two functions:
  rag::index   — read a directory of documents, chunk them, store in state
  rag::search  — simple keyword search over stored chunks (the agent calls this)

Try:
  # Put some .md or .txt files in data/docs/
  mkdir -p data/docs
  echo "iii is a process communication engine" > data/docs/about.txt
  echo "Workers register functions on the bus" > data/docs/workers.txt

  # Index them
  iii call rag::index --json '{"dir":"data/docs"}'

  # Ask the agent a question — it can call rag::search
  iii call harness::send --json '{
    "session_id": "rag-demo",
    "message": "What is iii? Use rag::search to find out.",
    "options": {"functions": {"allow": ["rag::search"]}}
  }'
"""

import os
import sys
import threading
from pathlib import Path

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="rag"),
)

DOCS_DIR = os.environ.get("DOCS_DIR", "./data/docs")
CHUNK_SIZE = 200  # chars per chunk (simple fixed-size for demo)


# ── indexing ────────────────────────────────────────────────────────────────


def index(payload: dict) -> dict:
    """Read all text files in a directory, chunk them, store in state."""
    directory = payload.get("dir", DOCS_DIR)
    path = Path(directory)
    if not path.exists():
        return {"error": f"directory not found: {directory}"}

    indexed = 0
    for filepath in path.rglob("*"):
        if not filepath.is_file() or filepath.suffix not in (".txt", ".md"):
            continue

        text = filepath.read_text()
        # Simple fixed-size chunking
        chunks = [
            text[i : i + CHUNK_SIZE] for i in range(0, len(text), CHUNK_SIZE)
        ]

        for i, chunk in enumerate(chunks):
            key = f"{filepath.stem}_{i}"
            worker.trigger(
                function_id="state::set",
                payload={
                    "scope": "rag_chunks",
                    "key": key,
                    "value": {
                        "source": str(filepath),
                        "chunk_index": i,
                        "text": chunk,
                    },
                },
                action="void",
            )
            indexed += 1

    return {"ok": True, "chunks_indexed": indexed, "dir": directory}


# ── search (agent-callable) ─────────────────────────────────────────────────


def search(payload: dict) -> dict:
    """Simple keyword search over stored chunks. The agent calls this."""
    query = payload.get("query", "").lower()
    if not query:
        return {"error": "query required"}

    result = worker.trigger(
        function_id="state::list",
        payload={"scope": "rag_chunks"},
    )
    chunks = result.get("values", [])

    # Simple substring matching (a real system would use embeddings)
    terms = query.split()
    matches = []
    for chunk in chunks:
        text = chunk.get("text", "").lower()
        score = sum(1 for term in terms if term in text)
        if score > 0:
            matches.append({
                "source": chunk.get("source"),
                "text": chunk.get("text"),
                "score": score,
            })

    matches.sort(key=lambda x: x["score"], reverse=True)
    return {"query": query, "matches": matches[:5]}


worker.register_function("rag::index", index)
worker.register_function("rag::search", search)


if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print(f"rag worker: index from {DOCS_DIR}, search over 'rag_chunks' scope")
    threading.Event().wait()
