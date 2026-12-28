"""A notes CRUD worker backed by the state worker.

Demonstrates: calling another worker's functions from inside your handler.
Every note lives at scope='notes', key=<id> in the state worker.
"""

import os
import sys
import threading
import uuid

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="notes"),
)

SCOPE = "notes"


def _state_call(function_id: str, payload: dict) -> dict:
    """Call a state:: function through the bus."""
    return worker.call({"function_id": function_id, "payload": payload})


def create(payload: dict) -> dict:
    note_id = str(uuid.uuid4())[:8]
    note = {
        "id": note_id,
        "title": payload.get("title", "Untitled"),
        "body": payload.get("body", ""),
    }
    _state_call("state::set", {"scope": SCOPE, "key": note_id, "value": note})
    return note


def read(payload: dict) -> dict:
    note_id = payload.get("id")
    if not note_id:
        return {"error": "id is required"}
    result = _state_call("state::get", {"scope": SCOPE, "key": note_id})
    if result.get("value") is None:
        return {"error": "not found"}
    return result["value"]


def update(payload: dict) -> dict:
    note_id = payload.get("id")
    if not note_id:
        return {"error": "id is required"}
    existing = _state_call("state::get", {"scope": SCOPE, "key": note_id})
    if existing.get("value") is None:
        return {"error": "not found"}
    note = existing["value"]
    if "title" in payload:
        note["title"] = payload["title"]
    if "body" in payload:
        note["body"] = payload["body"]
    _state_call("state::set", {"scope": SCOPE, "key": note_id, "value": note})
    return note


def delete(payload: dict) -> dict:
    note_id = payload.get("id")
    if not note_id:
        return {"error": "id is required"}
    _state_call("state::delete", {"scope": SCOPE, "key": note_id})
    return {"deleted": note_id}


def list_all(payload: dict) -> dict:
    result = _state_call("state::list", {"scope": SCOPE})
    return {"notes": result.get("values", [])}


worker.register_function("notes::create", create)
worker.register_function("notes::read", read)
worker.register_function("notes::update", update)
worker.register_function("notes::delete", delete)
worker.register_function("notes::list", list_all)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("notes worker: registered notes::create/read/update/delete/list")
    threading.Event().wait()
