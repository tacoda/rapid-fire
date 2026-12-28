"""Worker B — serves functions on 'server-b' and calls worker A remotely.

Demonstrates: a worker that connects to its local engine AND makes calls
to functions hosted on a remote engine (simulated here on the same engine,
but in production would be wss://remote-server:49134).

Functions:
  worker_b::process  — process data on server B
  worker_b::call_remote — call worker A's function on the remote engine
"""

import os
import sys
import threading
from datetime import datetime, timezone

from iii import InitOptions, register_worker

ENGINE_URL = os.environ.get("ENGINE_URL", os.environ["III_URL"])
SERVER_ID = os.environ.get("SERVER_ID", "server-b")
REMOTE_ENGINE_URL = os.environ.get("REMOTE_ENGINE_URL", ENGINE_URL)

worker = register_worker(
    ENGINE_URL,
    InitOptions(worker_name="worker_b"),
)

# Separate connection to the remote engine
remote_worker = None
if REMOTE_ENGINE_URL != ENGINE_URL:
    remote_worker = register_worker(
        REMOTE_ENGINE_URL,
        InitOptions(worker_name="worker_b_remote"),
    )


def process(payload: dict) -> dict:
    """Process data on server B."""
    data = payload.get("data", "")
    return {
        "server": SERVER_ID,
        "processed": data,
        "result": f"processed by {SERVER_ID}: {data}",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def call_remote(payload: dict) -> dict:
    """Call worker A's function on the remote engine.

    In production, REMOTE_ENGINE_URL points to a different server.
    The remote_worker connection handles the cross-engine call.
    """
    function_id = payload.get("function_id", "worker_a::process")
    remote_payload = payload.get("payload", {})

    target = remote_worker if remote_worker else worker

    try:
        result = target.call({
            "function_id": function_id,
            "payload": remote_payload,
            "timeout_ms": 10000,
        })
        return {
            "ok": True,
            "called": function_id,
            "remote_engine": REMOTE_ENGINE_URL,
            "result": result,
        }
    except Exception as e:
        return {
            "ok": False,
            "called": function_id,
            "remote_engine": REMOTE_ENGINE_URL,
            "error": str(e),
        }


def status(payload: dict) -> dict:
    """Return server B status."""
    return {
        "server": SERVER_ID,
        "status": "healthy",
        "remote_engine": REMOTE_ENGINE_URL,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


worker.register_function("worker_b::process", process)
worker.register_function("worker_b::call_remote", call_remote)
worker.register_function("worker_b::status", status)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print(f"worker_b: serving on {SERVER_ID} (engine: {ENGINE_URL})")
    print(f"worker_b: remote engine: {REMOTE_ENGINE_URL}")
    threading.Event().wait()
