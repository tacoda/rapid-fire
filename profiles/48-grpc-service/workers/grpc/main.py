"""gRPC-style service — binary protocol with streaming.

Demonstrates: unary calls, server streaming, client streaming,
bidirectional streaming patterns over iii.

Note: A full gRPC implementation would use grpcio. This shows
the pattern of mapping gRPC service methods to iii functions,
with the http worker as the transport layer.

Functions:
  grpc::unary       — single request → single response
  grpc::server_stream — single request → stream of responses
  grpc::client_stream — stream of requests → single response
  grpc::bidi_stream — bidirectional streaming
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
    InitOptions(worker_name="grpc"),
)

SCOPE = "grpc:data"


def _state(fn, payload):
    return worker.call({"function_id": fn, "payload": payload})


def unary(payload: dict) -> dict:
    """Unary RPC: single request → single response."""
    body = payload.get("body", {})
    name = body.get("name", "World")
    return {
        "status_code": 200,
        "body": {"message": f"Hello, {name}!", "method": "unary"},
        "headers": {"Content-Type": "application/grpc+json"},
    }


def server_stream(payload: dict) -> dict:
    """Server streaming: single request → stream of responses."""
    body = payload.get("body", {})
    count = body.get("count", 5)

    # In production, this would stream responses over HTTP/2
    # Here we return all responses as a list (simulating the stream)
    responses = [
        {"sequence": i, "data": f"item-{i}", "timestamp": datetime.now(timezone.utc).isoformat()}
        for i in range(count)
    ]

    return {
        "status_code": 200,
        "body": {"stream": responses, "method": "server_stream"},
        "headers": {"Content-Type": "application/grpc+json"},
    }


def client_stream(payload: dict) -> dict:
    """Client streaming: stream of requests → single response."""
    body = payload.get("body", {})
    items = body.get("items", [])

    total = sum(len(str(item)) for item in items)
    return {
        "status_code": 200,
        "body": {
            "received": len(items),
            "total_chars": total,
            "method": "client_stream",
        },
    }


def bidi_stream(payload: dict) -> dict:
    """Bidirectional streaming: stream ↔ stream."""
    body = payload.get("body", {})
    messages = body.get("messages", [])

    responses = [
        {"echo": msg, "sequence": i}
        for i, msg in enumerate(messages)
    ]

    return {
        "status_code": 200,
        "body": {"responses": responses, "method": "bidi_stream"},
    }


worker.register_function("grpc::unary", unary)
worker.register_function("grpc::server_stream", server_stream)
worker.register_function("grpc::client_stream", client_stream)
worker.register_function("grpc::bidi_stream", bidi_stream)

for method, path in [
    ("unary", "/grpc.Unary"),
    ("server_stream", "/grpc.ServerStream"),
    ("client_stream", "/grpc.ClientStream"),
    ("bidi_stream", "/grpc.BidiStream"),
]:
    obs = worker.observe(
        {"function_id": "http::on-request", "args": {"method": "POST", "path": path}},
        f"grpc::{method}",
    )
    obs.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("grpc worker: 4 RPC patterns (unary, server_stream, client_stream, bidi_stream)")
    threading.Event().wait()
