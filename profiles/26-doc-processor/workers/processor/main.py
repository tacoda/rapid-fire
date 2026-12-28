"""AI document processing pipeline.

Try:
  # Upload a document for processing
  curl -X POST http://127.0.0.1:3111/documents \\
    -H 'Content-Type: application/json' \\
    -d '{"path":"/path/to/document.pdf","extract":["invoice_number","total","date"]}'

  # Check processing status:
  iii call processor::status --json '{}'
"""
import os, sys, threading, uuid
from datetime import datetime, timezone
from pathlib import Path
from iii import CallAction, InitOptions, register_worker

worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="processor"))
UPLOAD_DIR = os.environ.get("UPLOAD_DIR", "./data/uploads")

def _now(): return datetime.now(timezone.utc).isoformat()

def submit(payload: dict) -> dict:
    body = payload.get("body", {})
    doc_id = str(uuid.uuid4())[:8]
    path = body.get("path", "")
    extract_fields = body.get("extract", ["summary"])
    doc = {"doc_id": doc_id, "path": path, "extract": extract_fields,
            "status": "queued", "submitted_at": _now()}
    Path(UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    worker.call({"function_id": "state::set", "payload": {"scope": "documents", "key": doc_id, "value": doc}, "action": CallAction.Void()})
    worker.call({"function_id": "iii::durable::publish", "payload": {"topic": "documents", "data": doc}, "action": CallAction.Void()})
    return {"status_code": 202, "body": {"doc_id": doc_id, "status": "queued"}}

def process(payload: dict) -> dict:
    doc = payload.get("data", payload)
    doc_id = doc.get("doc_id")
    path = doc.get("path")
    fields = doc.get("extract", ["summary"])
    print(f"[processor] processing {doc_id}: {path}")
    result = worker.call({"function_id": "state::get", "payload": {"scope": "documents", "key": doc_id}})
    d = result or {}
    d["status"] = "processing"
    worker.call({"function_id": "state::set", "payload": {"scope": "documents", "key": doc_id, "value": d}, "action": CallAction.Void()})
    worker.call({"function_id": "harness::send", "payload": {
        "session_id": f"doc_{doc_id}",
        "message": (
            f"Process this document: {path}\\n"
            f"Extract these fields: {fields}\\n\\n"
            "1. Use document::read or pdf::read to read the file\\n"
            "2. Extract the requested fields\\n"
            f"3. Call processor::submit_extraction with doc_id='{doc_id}' and the extracted data"
        ),
        "options": {
            "functions": {"allow": ["document::*", "pdf::*", "processor::submit_extraction"]},
            "max_turns": 10,
        },
    }, "action": CallAction.Void()})
    return {"ok": True, "doc_id": doc_id}

def submit_extraction(payload: dict) -> dict:
    doc_id = payload.get("doc_id")
    data = payload.get("data", {})
    result = worker.call({"function_id": "state::get", "payload": {"scope": "documents", "key": doc_id}})
    d = result or {}
    d["extracted"] = data
    d["status"] = "complete"
    d["completed_at"] = _now()
    worker.call({"function_id": "state::set", "payload": {"scope": "documents", "key": doc_id, "value": d}, "action": CallAction.Void()})
    print(f"[processor] {doc_id} COMPLETE: {data}")
    return {"ok": True, "doc_id": doc_id, "status": "complete"}

def status(payload: dict) -> dict:
    result = worker.call({"function_id": "state::list", "payload": {"scope": "documents"}})
    return {"documents": result if isinstance(result, list) else []}

worker.register_function("processor::submit", submit)
worker.register_function("processor::process", process)
worker.register_function("processor::submit_extraction", submit_extraction)
worker.register_function("processor::status", status)
_obs = worker.observe({"function_id": "http::on-request", "args": {"path": "/documents", "method": "POST"}}, "processor::submit")
_obs.ready(timeout=30)
_obs = worker.observe({"function_id": "queue::on-message", "args": {"topic": "documents"}}, "processor::process")
_obs.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("processor worker: POST /documents → agent extraction → state")
    threading.Event().wait()
