"""Log collector that consumes from the 'logs' topic and aggregates in state.

Demonstrates: queue::on-message observer + state worker for log storage.

Storage pattern:
  - Each log level gets its own scope (logs:info, logs:error, etc.)
  - Within each scope, logs are stored under key 'entries' as a list
  - Stats are stored in scope 'logs:stats' under keys like 'count:info'
  - Use state::list_keys + state::get to read stats (state::list loses keys)

Try:
  iii call app::do_work --json '{"task":"process_order","level":"info"}'
  iii call app::do_work --json '{"task":"process_order","level":"error"}'
  iii call collector::query --json '{"level":"error"}'
  iii call collector::stats --json '{}'
"""

import os
import sys
import threading

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="collector"),
)

TOPIC = "logs"
MAX_PER_LEVEL = 100


def _state(function_id: str, payload: dict) -> dict:
    return worker.call({"function_id": function_id, "payload": payload})


def collect(log_event: dict) -> dict:
    """Consume one log event and store it by level."""
    level = log_event.get("level", "info")
    log_id = log_event.get("id", "unknown")

    # Store in level-specific scope under 'entries' key
    scope = f"logs:{level}"
    existing = _state("state::get", {"scope": scope, "key": "entries"})
    logs = existing if isinstance(existing, list) else []
    logs.append(log_event)
    if len(logs) > MAX_PER_LEVEL:
        logs = logs[-MAX_PER_LEVEL:]
    _state("state::set", {"scope": scope, "key": "entries", "value": logs})

    # Increment counter — read current value, then set new value
    count = _state("state::get", {"scope": "logs:stats", "key": f"count:{level}"}) or 0
    _state("state::set", {"scope": "logs:stats", "key": f"count:{level}", "value": count + 1})

    print(f"[collector] stored {level} log: {log_event.get('message', '')}", flush=True)
    return {"ok": True, "stored": log_id, "level": level}


def query(payload: dict) -> dict:
    """Query stored logs by level."""
    level = payload.get("level", "info")
    limit = payload.get("limit", 20)

    scope = f"logs:{level}"
    result = _state("state::get", {"scope": scope, "key": "entries"})
    logs = result if isinstance(result, list) else []

    return {"logs": logs[-limit:], "count": len(logs), "level": level}


def stats(payload: dict) -> dict:
    """Get log statistics by level using list_keys + get pattern."""
    keys_result = _state("state::list_keys", {"scope": "logs:stats"})
    keys = keys_result.get("keys", []) if isinstance(keys_result, dict) else []

    counts = {}
    for key in keys:
        if key.startswith("count:"):
            level = key[6:]
            value = _state("state::get", {"scope": "logs:stats", "key": key})
            counts[level] = value or 0

    return {"counts": counts, "total": sum(counts.values())}


worker.register_function("collector::collect", collect)
worker.register_function("collector::query", query)
worker.register_function("collector::stats", stats)

_obs = worker.observe(
    {"function_id": "queue::on-message", "args": {"topic": TOPIC}},
    "collector::collect",
    {"id": "collector-logs"},
)
_obs.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print(f"collector worker: consuming from '{TOPIC}' topic")
    threading.Event().wait()
