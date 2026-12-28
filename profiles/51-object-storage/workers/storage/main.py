"""Object storage — S3-compatible storage pattern.

Demonstrates: file upload, download, presigned URLs,
storage event notifications, metadata management.

Functions:
  storage::upload    — upload an object
  storage::download  — download an object
  storage::delete    — delete an object
  storage::list      — list objects in a bucket
  storage::presign   — generate presigned URL
  storage::metadata  — get object metadata

Note: In production, use S3, GCS, or Azure Blob. This shows
the pattern of abstracting storage behind iii functions,
with metadata in state and events via queue.
"""

import os
import sys
import threading
import json
import uuid
import hashlib
import base64
from datetime import datetime, timezone, timedelta

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="storage"),
)

OBJECTS_SCOPE = "storage:objects"
EVENTS_TOPIC = "storage:events"


def _state(fn, payload):
    return worker.call({"function_id": fn, "payload": payload})


def _emit_event(event_type: str, data: dict) -> None:
    worker.call({
        "function_id": "iii::durable::publish",
        "payload": {
            "topic": EVENTS_TOPIC,
            "data": {"type": event_type, "data": data, "timestamp": datetime.now(timezone.utc).isoformat()},
        },
    })


def upload(payload: dict) -> dict:
    """Upload an object to storage."""
    body = payload.get("body", {})
    bucket = body.get("bucket", "default")
    key = body.get("key", str(uuid.uuid4())[:8])
    content = body.get("content", "")
    content_type = body.get("content_type", "application/octet-stream")

    obj_id = f"{bucket}/{key}"
    content_hash = hashlib.sha256(content.encode()).hexdigest()[:16]

    obj = {
        "id": obj_id,
        "bucket": bucket,
        "key": key,
        "size": len(content),
        "content_type": content_type,
        "hash": content_hash,
        "content": base64.b64encode(content.encode()).decode(),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    _state("state::set", {"scope": OBJECTS_SCOPE, "key": obj_id, "value": obj})
    _emit_event("object.created", {"bucket": bucket, "key": key, "size": len(content)})

    return {"status_code": 201, "body": {"id": obj_id, "size": len(content), "hash": content_hash}}


def download(payload: dict) -> dict:
    """Download an object from storage."""
    query = payload.get("query_params", {})
    bucket = query.get("bucket", "default")
    key = query.get("key", "")
    obj_id = f"{bucket}/{key}"

    obj = _state("state::get", {"scope": OBJECTS_SCOPE, "key": obj_id})
    if obj is None:
        return {"status_code": 404, "body": {"error": "not found"}}

    content = base64.b64decode(obj.get("content", "")).decode()
    _emit_event("object.accessed", {"bucket": bucket, "key": key})

    return {
        "status_code": 200,
        "body": content,
        "headers": {"Content-Type": obj.get("content_type", "application/octet-stream")},
    }


def delete(payload: dict) -> dict:
    """Delete an object from storage."""
    query = payload.get("query_params", {})
    bucket = query.get("bucket", "default")
    key = query.get("key", "")
    obj_id = f"{bucket}/{key}"

    _state("state::delete", {"scope": OBJECTS_SCOPE, "key": obj_id})
    _emit_event("object.deleted", {"bucket": bucket, "key": key})

    return {"status_code": 200, "body": {"deleted": obj_id}}


def list_objects(payload: dict) -> dict:
    """List objects in a bucket."""
    query = payload.get("query_params", {})
    bucket = query.get("bucket", "default")
    prefix = query.get("prefix", "")

    keys_result = _state("state::list_keys", {"scope": OBJECTS_SCOPE})
    keys = keys_result.get("keys", []) if isinstance(keys_result, dict) else []

    objects = []
    for obj_id in keys:
        if obj_id.startswith(f"{bucket}/{prefix}"):
            obj = _state("state::get", {"scope": OBJECTS_SCOPE, "key": obj_id})
            if obj and isinstance(obj, dict):
                # Don't include content in listing
                objects.append({k: v for k, v in obj.items() if k != "content"})

    return {"status_code": 200, "body": {"objects": objects, "count": len(objects)}}


def presign(payload: dict) -> dict:
    """Generate a presigned URL for temporary access."""
    body = payload.get("body", {})
    bucket = body.get("bucket", "default")
    key = body.get("key", "")
    expires_in = body.get("expires_in", 3600)

    obj_id = f"{bucket}/{key}"
    obj = _state("state::get", {"scope": OBJECTS_SCOPE, "key": obj_id})
    if obj is None:
        return {"status_code": 404, "body": {"error": "not found"}}

    # In production: generate actual presigned URL with cloud provider
    token = hashlib.sha256(f"{obj_id}:{time.time()}".encode()).hexdigest()[:32]
    expires_at = (datetime.now(timezone.utc) + timedelta(seconds=expires_in)).isoformat()

    return {
        "status_code": 200,
        "body": {
            "url": f"/storage/download?bucket={bucket}&key={key}&token={token}",
            "expires_at": expires_at,
            "method": "GET",
        },
    }


def metadata(payload: dict) -> dict:
    """Get object metadata without content."""
    query = payload.get("query_params", {})
    bucket = query.get("bucket", "default")
    key = query.get("key", "")
    obj_id = f"{bucket}/{key}"

    obj = _state("state::get", {"scope": OBJECTS_SCOPE, "key": obj_id})
    if obj is None:
        return {"status_code": 404, "body": {"error": "not found"}}

    meta = {k: v for k, v in obj.items() if k != "content"}
    return {"status_code": 200, "body": meta}


import time

worker.register_function("storage::upload", upload)
worker.register_function("storage::download", download)
worker.register_function("storage::delete", delete)
worker.register_function("storage::list", list_objects)
worker.register_function("storage::presign", presign)
worker.register_function("storage::metadata", metadata)

for method, path, func in [
    ("POST", "/storage/upload", "storage::upload"),
    ("GET", "/storage/download", "storage::download"),
    ("DELETE", "/storage/object", "storage::delete"),
    ("GET", "/storage/list", "storage::list"),
    ("POST", "/storage/presign", "storage::presign"),
    ("GET", "/storage/metadata", "storage::metadata"),
]:
    obs = worker.observe(
        {"function_id": "http::on-request", "args": {"method": method, "path": path}},
        func,
    )
    obs.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("storage worker: S3-compatible object storage")
    threading.Event().wait()
