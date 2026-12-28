"""A demo app that exercises all iii primitives — visible in the console.

The console worker (package://console) provides a web UI at :3111 showing:
  - All registered functions across all workers
  - All active observers and their fire counts
  - Queue topic stats and message flow
  - State worker contents
  - Cron schedule status
  - Engine traces and errors

Try:
  1. Start: iii compose --up
  2. Open: http://127.0.0.1:3111
  3. Call functions and watch them appear:
     iii call app::greet --json '{"name":"World"}'
     iii call app::increment --json '{}'
     iii call app::emit_event --json '{"kind":"test"}'
"""

import os
import sys
import threading

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="app"),
)


def _state(function_id: str, payload: dict) -> dict:
    return worker.call({"function_id": function_id, "payload": payload})


def greet(payload: dict) -> dict:
    name = payload.get("name", "World")
    return {"message": f"Hello, {name}!", "worker": "app"}


def increment(payload: dict) -> dict:
    count = _state("state::get", {"scope": "app", "key": "counter"}) or 0
    count += 1
    _state("state::set", {"scope": "app", "key": "counter", "value": count})
    return {"counter": count}


def get_counter(payload: dict) -> dict:
    count = _state("state::get", {"scope": "app", "key": "counter"}) or 0
    return {"counter": count}


def emit_event(payload: dict) -> dict:
    kind = payload.get("kind", "custom")
    worker.call({
        "function_id": "iii::durable::publish",
        "payload": {"topic": "events", "data": {"kind": kind, "source": "app"}},
    })
    return {"ok": True, "emitted": kind}


def handle_event(event: dict) -> dict:
    kind = event.get("kind", "unknown")
    print(f"[app] received event: {kind}", flush=True)
    count = _state("state::get", {"scope": "app", "key": f"event:{kind}"}) or 0
    _state("state::set", {"scope": "app", "key": f"event:{kind}", "value": count + 1})
    return {"ok": True, "kind": kind, "count": count + 1}


def tick(payload: dict) -> dict:
    count = _state("state::get", {"scope": "app", "key": "ticks"}) or 0
    _state("state::set", {"scope": "app", "key": "ticks", "value": count + 1})
    print(f"[app] cron tick #{count + 1}", flush=True)
    return {"tick": count + 1}


worker.register_function("app::greet", greet)
worker.register_function("app::increment", increment)
worker.register_function("app::get_counter", get_counter)
worker.register_function("app::emit_event", emit_event)
worker.register_function("app::handle_event", handle_event)
worker.register_function("app::tick", tick)

_obs1 = worker.observe(
    {"function_id": "queue::on-message", "args": {"topic": "events"}},
    "app::handle_event",
    {"id": "app-events"},
)
_obs1.ready(timeout=30)

_obs2 = worker.observe(
    {"function_id": "cron::on-tick", "args": {"expression": "*/10 * * * * *"}},
    "app::tick",
    {"id": "app-tick"},
)
_obs2.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("app worker: full-stack demo — open console at http://127.0.0.1:3111")
    threading.Event().wait()
