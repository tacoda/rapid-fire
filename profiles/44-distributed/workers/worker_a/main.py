"""Worker A — serves functions on 'server-a'.

In a distributed deployment, this worker would run on a separate server
with its own iii engine. Other servers call its functions via the gateway.

Functions:
  worker_a::process  — process data on server A
  worker_a::status   — return server A status
"""

import os
import sys
import threading
from datetime import datetime, timezone

from iii import InitOptions, register_worker

ENGINE_URL = os.environ.get("ENGINE_URL", os.environ["III_URL"])
SERVER_ID = os.environ.get("SERVER_ID", "server-a")

worker = register_worker(
    ENGINE_URL,
    InitOptions(worker_name="worker_a"),
)


def process(payload: dict) -> dict:
    """Process data on server A."""
    data = payload.get("data", "")
    return {
        "server": SERVER_ID,
        "processed": data,
        "result": f"processed by {SERVER_ID}: {data}",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def status(payload: dict) -> dict:
    """Return server A status."""
    return {
        "server": SERVER_ID,
        "status": "healthy",
        "uptime": "running",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


worker.register_function("worker_a::process", process)
worker.register_function("worker_a::status", status)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print(f"worker_a: serving on {SERVER_ID} (engine: {ENGINE_URL})")
    threading.Event().wait()
