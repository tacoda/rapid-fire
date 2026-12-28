"""Server-Sent Events — one-way server push.

Demonstrates: SSE endpoint, event streaming, periodic updates,
client subscription management.

Functions:
  sse::subscribe  — client subscribes to event stream
  sse::publish    — publish event to all subscribers
  sse::tick       — periodic event generation (cron)

Note: SSE uses HTTP with Content-Type: text/event-stream.
The http worker handles the connection; this worker manages
subscriptions and event publishing.
"""

import os
import sys
import threading
import json
import uuid
import time
from datetime import datetime, timezone

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="sse"),
)

SUBSCRIBERS_SCOPE = "sse:subscribers"
EVENTS_SCOPE = "sse:events"


def _state(fn, payload):
    return worker.call({"function_id": fn, "payload": payload})


def subscribe(payload: dict) -> dict:
    """Register a new SSE subscriber."""
    body = payload.get("body", {})
    sub_id = str(uuid.uuid4())[:8]
    topic = body.get("topic", "all")

    sub = {
        "id": sub_id,
        "topic": topic,
        "subscribed_at": datetime.now(timezone.utc).isoformat(),
        "status": "active",
    }
    _state("state::set", {"scope": SUBSCRIBERS_SCOPE, "key": sub_id, "value": sub})

    return {
        "status_code": 200,
        "body": {"subscriber_id": sub_id, "topic": topic},
        "headers": {"Content-Type": "text/event-stream"},
    }


def publish(payload: dict) -> dict:
    """Publish an event to all subscribers."""
    body = payload.get("body", {})
    topic = body.get("topic", "all")
    data = body.get("data", {})

    event_id = str(uuid.uuid4())[:8]
    event = {
        "id": event_id,
        "topic": topic,
        "data": data,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    _state("state::set", {"scope": EVENTS_SCOPE, "key": event_id, "value": event})

    # Count matching subscribers
    keys_result = _state("state::list_keys", {"scope": SUBSCRIBERS_SCOPE})
    keys = keys_result.get("keys", []) if isinstance(keys_result, dict) else []
    count = 0
    for key in keys:
        sub = _state("state::get", {"scope": SUBSCRIBERS_SCOPE, "key": key})
        if sub and isinstance(sub, dict) and sub.get("status") == "active":
            if sub.get("topic") == topic or sub.get("topic") == "all":
                count += 1

    return {
        "status_code": 200,
        "body": {"event_id": event_id, "subscribers_notified": count},
    }


def tick(payload: dict) -> dict:
    """Periodic event generation via cron."""
    event_id = str(uuid.uuid4())[:8]
    event = {
        "id": event_id,
        "topic": "tick",
        "data": {"tick": int(time.time())},
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    _state("state::set", {"scope": EVENTS_SCOPE, "key": event_id, "value": event})
    print(f"[sse] tick event: {event_id}", flush=True)
    return {"ok": True, "event_id": event_id}


worker.register_function("sse::subscribe", subscribe)
worker.register_function("sse::publish", publish)
worker.register_function("sse::tick", tick)

_obs1 = worker.observe(
    {"function_id": "http::on-request", "args": {"method": "POST", "path": "/sse/subscribe"}},
    "sse::subscribe",
)
_obs1.ready(timeout=30)
_obs2 = worker.observe(
    {"function_id": "http::on-request", "args": {"method": "POST", "path": "/sse/publish"}},
    "sse::publish",
)
_obs2.ready(timeout=30)
_obs3 = worker.observe(
    {"function_id": "cron::on-tick", "args": {"expression": "*/5 * * * * *"}},
    "sse::tick",
)
_obs3.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("sse worker: Server-Sent Events — subscribe, publish, tick every 5s")
    threading.Event().wait()
