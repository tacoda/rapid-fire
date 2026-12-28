"""Real-time dashboard: state changes → stream events → HTTP view.

Demonstrates: state triggers (react to writes) + stream (event log) +
http (serve current view). A write anywhere on the bus updates the
dashboard.

Try:
  # Update a metric — the dashboard view changes immediately
  iii call dashboard::set_metric --json '{"name":"requests","value":42}'
  iii call dashboard::set_metric --json '{"name":"errors","value":3}'

  # Read the current dashboard
  curl http://127.0.0.1:3111/dashboard

  # See the event stream
  iii call stream::list --json '{"stream":"dashboard-events"}'
"""

import os
import sys
import threading
from datetime import datetime, timezone

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="dashboard"),
)

STREAM = "dashboard-events"


# ── write side: set a metric ────────────────────────────────────────────────


def set_metric(payload: dict) -> dict:
    name = payload.get("name")
    value = payload.get("value")
    if not name:
        return {"error": "name required"}

    # Write to state — this fires the state trigger below
    worker.trigger(
        function_id="state::set",
        payload={"scope": "metrics", "key": name, "value": value},
    )
    return {"ok": True, "name": name, "value": value}


# ── reactive side: state trigger fires on every metric change ───────────────


def on_metric_change(payload: dict) -> dict:
    """Bound to a state trigger — fires after every state::set on 'metrics'."""
    event_type = payload.get("event_type", "")
    key = payload.get("key", "")
    new_value = payload.get("new_value")

    print(f"[reactive] metric '{key}' {event_type}: {new_value}")

    # Append to the event stream
    worker.trigger(
        function_id="stream::append",
        payload={
            "stream": STREAM,
            "item": {
                "metric": key,
                "value": new_value,
                "event": event_type,
                "at": datetime.now(timezone.utc).isoformat(),
            },
        },
        action="void",
    )
    return {"ok": True}


# ── read side: HTTP endpoint serving the current view ───────────────────────


def get_dashboard(payload: dict) -> dict:
    metrics = worker.trigger(
        function_id="state::list",
        payload={"scope": "metrics"},
    )
    events = worker.trigger(
        function_id="stream::list",
        payload={"stream": STREAM},
    )
    return {
        "status_code": 200,
        "body": {
            "metrics": metrics.get("values", {}),
            "recent_events": events.get("items", [])[-10:],
        },
    }


# ── register ────────────────────────────────────────────────────────────────

worker.register_function("dashboard::set_metric", set_metric)
worker.register_function("dashboard::on_change", on_metric_change)
worker.register_function("dashboard::view", get_dashboard)

# React to every write in the 'metrics' scope
worker.observe(
    {
        "function_id": "state",
        "args": {"scope": "metrics"},
    },
    "dashboard::on_change",
)

# HTTP endpoint
worker.observe(
    {
        "function_id": "http",
        "args": {"api_path": "/dashboard", "http_method": "GET"},
    },
    "dashboard::view",
)


if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("dashboard worker: state triggers → stream → http :3111/dashboard")
    threading.Event().wait()
