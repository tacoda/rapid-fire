"""HTTP-exposed notes API.

Binds http triggers to handler functions. Every route is a normal iii
function — the http worker just translates requests into invocations.

Routes:
  GET    /notes          → api::list
  POST   /notes          → api::create
  GET    /notes/:id      → api::read
  PUT    /notes/:id      → api::update
  DELETE /notes/:id      → api::delete
  GET    /health         → api::health
"""

import os
import sys
import threading
import uuid

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="api"),
)

SCOPE = "notes"


def _state(function_id: str, payload: dict) -> dict:
    return worker.call({"function_id": function_id, "payload": payload})


# ── handlers ────────────────────────────────────────────────────────────────


def health(payload: dict) -> dict:
    return {"status": "ok", "worker": "api"}


def list_notes(payload: dict) -> dict:
    result = _state("state::list", {"scope": SCOPE})
    notes = result.get("values", [])
    return {
        "status_code": 200,
        "body": {"notes": notes, "count": len(notes)},
    }


def create_note(payload: dict) -> dict:
    body = payload.get("body", {})
    note_id = str(uuid.uuid4())[:8]
    note = {
        "id": note_id,
        "title": body.get("title", "Untitled"),
        "body": body.get("body", ""),
    }
    _state("state::set", {"scope": SCOPE, "key": note_id, "value": note})
    return {"status_code": 201, "body": note}


def read_note(payload: dict) -> dict:
    note_id = payload.get("path_params", {}).get("id")
    result = _state("state::get", {"scope": SCOPE, "key": note_id})
    if result.get("value") is None:
        return {"status_code": 404, "body": {"error": "not found"}}
    return {"status_code": 200, "body": result["value"]}


def update_note(payload: dict) -> dict:
    note_id = payload.get("path_params", {}).get("id")
    body = payload.get("body", {})
    existing = _state("state::get", {"scope": SCOPE, "key": note_id})
    if existing.get("value") is None:
        return {"status_code": 404, "body": {"error": "not found"}}
    note = existing["value"]
    if "title" in body:
        note["title"] = body["title"]
    if "body" in body:
        note["body"] = body["body"]
    _state("state::set", {"scope": SCOPE, "key": note_id, "value": note})
    return {"status_code": 200, "body": note}


def delete_note(payload: dict) -> dict:
    note_id = payload.get("path_params", {}).get("id")
    _state("state::delete", {"scope": SCOPE, "key": note_id})
    return {"status_code": 200, "body": {"deleted": note_id}}


# ── register functions + bind http triggers ─────────────────────────────────

worker.register_function("api::health", health)
worker.register_function("api::list", list_notes)
worker.register_function("api::create", create_note)
worker.register_function("api::read", read_note)
worker.register_function("api::update", update_note)
worker.register_function("api::delete", delete_note)

worker.observe(
    {"function_id": "http::on-request", "args": {"path": "/health", "method": "GET"}},
    "api::health",
)
worker.observe(
    {"function_id": "http::on-request", "args": {"path": "/notes", "method": "GET"}},
    "api::list",
)
worker.observe(
    {"function_id": "http::on-request", "args": {"path": "/notes", "method": "POST"}},
    "api::create",
)
worker.observe(
    {"function_id": "http::on-request", "args": {"path": "/notes/:id", "method": "GET"}},
    "api::read",
)
worker.observe(
    {"function_id": "http::on-request", "args": {"path": "/notes/:id", "method": "PUT"}},
    "api::update",
)
worker.observe(
    {"function_id": "http::on-request", "args": {"path": "/notes/:id", "method": "DELETE"}},
    "api::delete",
)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("api worker: 6 routes bound on :3111")
    threading.Event().wait()
