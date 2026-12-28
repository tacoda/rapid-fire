"""Gateway worker — routes calls across multiple iii engines.

Demonstrates: a distributed gateway pattern where a single entry point
routes function calls to workers on different servers (each with their
own iii engine).

In production:
  - Server A runs engine A with worker_a
  - Server B runs engine B with worker_b
  - Gateway runs on yet another server (or as a sidecar)
  - Gateway connects to all engines and routes calls

Functions:
  gateway::route     — route a call to the appropriate server
  gateway::broadcast — call a function on ALL servers
  gateway::servers   — list all known servers
"""

import os
import sys
import threading
from datetime import datetime, timezone

from iii import InitOptions, register_worker

ENGINE_URL = os.environ.get("ENGINE_URL", os.environ["III_URL"])
REMOTE_ENGINES = os.environ.get("REMOTE_ENGINES", "").split(",")
REMOTE_ENGINES = [e.strip() for e in REMOTE_ENGINES if e.strip()]

worker = register_worker(
    ENGINE_URL,
    InitOptions(worker_name="gateway"),
)

# Connections to remote engines
remote_connections = {}
for url in REMOTE_ENGINES:
    if url != ENGINE_URL:
        try:
            remote_connections[url] = register_worker(
                url,
                InitOptions(worker_name=f"gateway_remote_{len(remote_connections)}"),
            )
        except Exception as e:
            print(f"[gateway] failed to connect to {url}: {e}", flush=True)

# Server registry: maps server_id -> engine connection
SERVERS = {
    "server-a": worker,  # local
    "server-b": remote_connections.get(REMOTE_ENGINES[0], worker) if REMOTE_ENGINES else worker,
}


def route(payload: dict) -> dict:
    """Route a function call to the appropriate server."""
    server_id = payload.get("server", "server-a")
    function_id = payload.get("function_id", "")
    call_payload = payload.get("payload", {})

    if server_id not in SERVERS:
        return {"ok": False, "error": f"unknown server: {server_id}"}

    conn = SERVERS[server_id]
    try:
        result = conn.call({
            "function_id": function_id,
            "payload": call_payload,
            "timeout_ms": 10000,
        })
        return {
            "ok": True,
            "server": server_id,
            "function_id": function_id,
            "result": result,
        }
    except Exception as e:
        return {
            "ok": False,
            "server": server_id,
            "function_id": function_id,
            "error": str(e),
        }


def broadcast(payload: dict) -> dict:
    """Call a function on ALL servers and collect results."""
    function_id = payload.get("function_id", "")
    call_payload = payload.get("payload", {})

    results = {}
    for server_id, conn in SERVERS.items():
        try:
            result = conn.call({
                "function_id": function_id,
                "payload": call_payload,
                "timeout_ms": 10000,
            })
            results[server_id] = {"ok": True, "result": result}
        except Exception as e:
            results[server_id] = {"ok": False, "error": str(e)}

    return {
        "function_id": function_id,
        "servers": list(SERVERS.keys()),
        "results": results,
    }


def servers(payload: dict) -> dict:
    """List all known servers and their status."""
    status = {}
    for server_id, conn in SERVERS.items():
        try:
            result = conn.call({
                "function_id": f"{server_id.replace('-', '_')}::status",
                "payload": {},
                "timeout_ms": 5000,
            })
            status[server_id] = {"ok": True, "status": result}
        except Exception as e:
            status[server_id] = {"ok": False, "error": str(e)}

    return {
        "servers": list(SERVERS.keys()),
        "remote_engines": REMOTE_ENGINES,
        "status": status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


worker.register_function("gateway::route", route)
worker.register_function("gateway::broadcast", broadcast)
worker.register_function("gateway::servers", servers)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print(f"gateway: routing to {len(SERVERS)} servers")
    print(f"  local engine: {ENGINE_URL}")
    for url in REMOTE_ENGINES:
        print(f"  remote engine: {url}")
    threading.Event().wait()
