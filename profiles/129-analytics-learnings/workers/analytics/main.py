"""Analytics & learnings (practice) — events -> metrics -> dashboard, and an
eval-driven learning loop that keeps the best-performing config.

Practices that recur at every level: measure what happens (analytics), then
feed the measurements back to improve the system (learnings).
"""
import os, sys, threading, uuid, json
from datetime import datetime, timezone
from iii import InitOptions, register_worker

worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="analytics"))

def _s(fn, p):
    return worker.call({"function_id": fn, "payload": p})

EV = "analytics:events"
PROFILE = "analytics:profile"

def _now():
    return datetime.now(timezone.utc).isoformat()

def event(payload):
    body = payload.get("body", {})
    etype = body.get("type", "custom")
    eid = str(uuid.uuid4())[:8]
    e = {"id": eid, "type": etype, "data": body.get("data", {}), "at": _now()}
    _s("state::set", {"scope": EV, "key": eid, "value": e})
    _s("queue::publish", {"topic": "analytics.events", "data": e})  # durable stream for processors
    return {"status_code": 201, "body": e}

def metrics(payload):
    keys = _s("state::list_keys", {"scope": EV})
    ks = keys.get("keys", []) if isinstance(keys, dict) else []
    counts = {}
    total = 0
    for k in ks:
        v = _s("state::get", {"scope": EV, "key": k})
        if v:
            counts[v.get("type", "?")] = counts.get(v.get("type", "?"), 0) + 1
            total += 1
    return {"status_code": 200, "body": {"total_events": total, "by_type": counts}}

def evaluate(payload):
    """Record an eval result; if it beats the current best, promote the config (learnings loop)."""
    body = payload.get("body", {})
    score = float(body.get("score", 0.0))
    cfg = body.get("config", {})
    cur = _s("state::get", {"scope": PROFILE, "key": "current"}) or {"score": -1.0, "config": {}}
    if score > cur.get("score", -1.0):
        cur = {"score": score, "config": cfg, "at": _now()}
        _s("state::set", {"scope": PROFILE, "key": "current", "value": cur})
        promoted = True
    else:
        promoted = False
    return {"status_code": 200, "body": {"score": score, "promoted": promoted, "best": cur}}

def profile(payload):
    cur = _s("state::get", {"scope": PROFILE, "key": "current"}) or {"score": None, "config": {}}
    return {"status_code": 200, "body": cur}

worker.register_function("analytics::event", event)
worker.register_function("analytics::metrics", metrics)
worker.register_function("analytics::evaluate", evaluate)
worker.register_function("analytics::profile", profile)
for m, p, f in [("POST", "/analytics/event", "analytics::event"),
                ("GET", "/analytics/metrics", "analytics::metrics"),
                ("POST", "/analytics/eval", "analytics::evaluate"),
                ("GET", "/analytics/profile", "analytics::profile")]:
    o = worker.observe({"function_id": "http::on-request", "args": {"method": m, "path": p}}, f)
    o.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("analytics worker: event/metrics/evaluate/profile")
    threading.Event().wait()
