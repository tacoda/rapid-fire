"""Search indexer with inverted index in state."""
import os, sys, threading, re
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="search"))

def _state(fn, p): return worker.call({"function_id": fn, "payload": p})

def tokenize(text):
    return re.findall(r"\w+", text.lower())

def index_doc(payload):
    doc_id = payload.get("id")
    text = payload.get("text", "")
    tokens = tokenize(text)
    for token in set(tokens):
        r = _state("state::get", {"scope": "index", "key": token})
        docs = r.get("value") or []
        if doc_id not in docs:
            docs.append(doc_id)
            _state("state::set", {"scope": "index", "key": token, "value": docs})
    _state("state::set", {"scope": "docs", "key": doc_id, "value": {"text": text, "tokens": tokens}})
    return {"ok": True, "id": doc_id, "tokens": len(set(tokens))}

def search(payload):
    data = payload.get("input", payload)
    query = data.get("query_params", {}).get("q", "")
    tokens = tokenize(query)
    if not tokens:
        return {"status_code": 400, "body": {"error": "q required"}}
    results = {}
    for token in tokens:
        r = _state("state::get", {"scope": "index", "key": token})
        for doc_id in (r.get("value") or []):
            results[doc_id] = results.get(doc_id, 0) + 1
    ranked = sorted(results.items(), key=lambda x: -x[1])
    docs = []
    for doc_id, score in ranked:
        r = _state("state::get", {"scope": "docs", "key": doc_id})
        doc = r.get("value") or {}
        docs.append({"id": doc_id, "score": score, "text": doc.get("text", "")[:100]})
    return {"status_code": 200, "body": {"query": query, "results": docs}}

worker.register_function("search::index", index_doc)
worker.register_function("search::query", search)
worker.observe({"function_id": "http::on-request", "args": {"method": "GET", "path": "/search"}}, "search::query")

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("search-indexer: POST documents, GET /search?q=...")
    threading.Event().wait()
