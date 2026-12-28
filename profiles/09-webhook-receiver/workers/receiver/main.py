"""Webhook receiver: HTTP in → validate → queue → async process → store.

Demonstrates: http::on-request observer + queue publish + durable subscriber + state.
The full async ingestion pattern.

Try:
  curl -X POST http://127.0.0.1:3111/webhooks/orders \\
    -H 'Content-Type: application/json' \\
    -d '{"order_id":"ord_123","amount":99.99,"customer":"alice"}'

  # Check what was processed:
  iii call state::list --json '{"scope":"orders"}'
"""

import os
import sys
import threading
import uuid
from datetime import datetime, timezone

from iii import CallAction, InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="receiver"),
)


# ── HTTP endpoint: receive webhook ──────────────────────────────────────────


def receive_webhook(payload: dict) -> dict:
    """HTTP POST /webhooks/orders — validate and enqueue."""
    body = payload.get("body", {})
    source = payload.get("query_params", {}).get("source", "unknown")

    # Validate
    if not body.get("order_id"):
        return {"status_code": 400, "body": {"error": "order_id required"}}

    # Enrich
    event = {
        "event_id": str(uuid.uuid4())[:8],
        "source": source,
        "received_at": datetime.now(timezone.utc).isoformat(),
        "data": body,
    }

    # Push to queue for async processing — return immediately
    worker.call({"function_id": "iii::durable::publish", "payload": {"topic": "webhooks", "data": event}, "action": CallAction.Void()})

    return {
        "status_code": 202,
        "body": {"accepted": True, "event_id": event["event_id"]},
    }


# ── Queue consumer: process webhook ─────────────────────────────────────────


def process_webhook(payload: dict) -> dict:
    """Consume from the 'webhooks' queue."""
    event = payload.get("data", payload)
    data = event.get("data", {})
    order_id = data.get("order_id")

    print(f"[processor] handling webhook {event.get('event_id')}: order={order_id}")

    # Simulate processing: store the order in state
    worker.call({"function_id": "state::set", "payload": {
            "scope": "orders",
            "key": order_id,
            "value": {
                **data,
                "event_id": event.get("event_id"),
                "source": event.get("source"),
                "processed_at": datetime.now(timezone.utc).isoformat(),
            },
        }, "action": CallAction.Void()})

    return {"ok": True, "order_id": order_id}


# ── register ────────────────────────────────────────────────────────────────

worker.register_function("receiver::webhook", receive_webhook)
worker.register_function("receiver::process", process_webhook)

# HTTP route
_obs = worker.observe(
    {
        "function_id": "http::on-request",
        "args": {"path": "/webhooks/orders", "method": "POST"},
    },
    "receiver::webhook",
)
_obs.ready(timeout=30)

# Queue consumer
_obs = worker.observe(
    {
        "function_id": "queue::on-message",
        "args": {"topic": "webhooks"},
    },
    "receiver::process",
)
_obs.ready(timeout=30)


if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("receiver worker: POST /webhooks/orders → queue 'webhooks' → state")
    threading.Event().wait()
