"""WebSocket server — bidirectional real-time communication.

Demonstrates: HTTP upgrade to WebSocket, bidirectional messaging,
connection management, broadcasting to connected clients.

Functions:
  ws::connect    — handle new WebSocket connection
  ws::message    — handle incoming message
  ws::broadcast  — send message to all connected clients
  ws::disconnect — handle client disconnect

Note: iii's http worker handles the WebSocket upgrade. This worker
manages connection state and message routing.
"""

import os
import sys
import threading
import json
import uuid
from datetime import datetime, timezone

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="ws"),
)

CONNECTIONS_SCOPE = "ws:connections"
MESSAGES_SCOPE = "ws:messages"


def _state(fn, payload):
    return worker.call({"function_id": fn, "payload": payload})


def connect(payload: dict) -> dict:
    """Register a new WebSocket connection."""
    conn_id = str(uuid.uuid4())[:8]
    client_id = payload.get("client_id", conn_id)

    conn = {
        "id": conn_id,
        "client_id": client_id,
        "connected_at": datetime.now(timezone.utc).isoformat(),
        "status": "active",
    }
    _state("state::set", {"scope": CONNECTIONS_SCOPE, "key": conn_id, "value": conn})

    return {"status_code": 200, "body": {"connection_id": conn_id, "status": "connected"}}


def message(payload: dict) -> dict:
    """Handle incoming WebSocket message."""
    conn_id = payload.get("connection_id", "")
    msg = payload.get("message", {})

    # Store message
    msg_id = str(uuid.uuid4())[:8]
    _state("state::set", {
        "scope": MESSAGES_SCOPE,
        "key": msg_id,
        "value": {
            "id": msg_id,
            "connection_id": conn_id,
            "message": msg,
            "received_at": datetime.now(timezone.utc).isoformat(),
        },
    })

    # Echo back (in production, route to other clients)
    return {
        "status_code": 200,
        "body": {
            "echo": msg,
            "message_id": msg_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    }


def broadcast(payload: dict) -> dict:
    """Broadcast a message to all connected clients."""
    msg = payload.get("message", {})

    # Get all active connections
    keys_result = _state("state::list_keys", {"scope": CONNECTIONS_SCOPE})
    keys = keys_result.get("keys", []) if isinstance(keys_result, dict) else []

    sent_to = []
    for conn_id in keys:
        conn = _state("state::get", {"scope": CONNECTIONS_SCOPE, "key": conn_id})
        if conn and isinstance(conn, dict) and conn.get("status") == "active":
            sent_to.append(conn_id)

    return {
        "status_code": 200,
        "body": {
            "broadcast": msg,
            "sent_to": sent_to,
            "count": len(sent_to),
        },
    }


def disconnect(payload: dict) -> dict:
    """Handle client disconnect."""
    conn_id = payload.get("connection_id", "")
    conn = _state("state::get", {"scope": CONNECTIONS_SCOPE, "key": conn_id})
    if conn and isinstance(conn, dict):
        conn["status"] = "disconnected"
        conn["disconnected_at"] = datetime.now(timezone.utc).isoformat()
        _state("state::set", {"scope": CONNECTIONS_SCOPE, "key": conn_id, "value": conn})

    return {"status_code": 200, "body": {"disconnected": conn_id}}


worker.register_function("ws::connect", connect)
worker.register_function("ws::message", message)
worker.register_function("ws::broadcast", broadcast)
worker.register_function("ws::disconnect", disconnect)

# HTTP endpoints for WebSocket lifecycle
_obs1 = worker.observe(
    {"function_id": "http::on-request", "args": {"method": "POST", "path": "/ws/connect"}},
    "ws::connect",
)
_obs1.ready(timeout=30)
_obs2 = worker.observe(
    {"function_id": "http::on-request", "args": {"method": "POST", "path": "/ws/message"}},
    "ws::message",
)
_obs2.ready(timeout=30)
_obs3 = worker.observe(
    {"function_id": "http::on-request", "args": {"method": "POST", "path": "/ws/broadcast"}},
    "ws::broadcast",
)
_obs3.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("ws worker: WebSocket server — connect, message, broadcast")
    threading.Event().wait()
