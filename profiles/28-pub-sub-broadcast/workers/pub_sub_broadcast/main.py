"""Pub/sub broadcast: one publisher, many subscribers via observers.

Demonstrates: observers as pub/sub. One function call fans out to every
observer. No queue worker needed for broadcast patterns.

Try:
  iii call broadcaster::publish --json '{"event":"user.signup","data":{"user":"alice"}}'
  iii call state::list --json '{"scope":"submissions"}'
"""

import os, sys, threading, time
from iii import CallAction, InitOptions, register_worker

worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="broadcaster"))

# ── the event function: all subscribers observe this ──────────────────────

def on_event(payload: dict) -> dict:
    """Published when an event occurs. All subscribers observe this."""
    return payload

worker.register_function("broadcaster::event", on_event,
    description="Broadcast event. Observe to subscribe.")

# ── three subscribers, each observing the same event ─────────────────────

def make_subscriber(name: str):
    def handler(payload: dict) -> dict:
        data = payload.get("input", payload)
        event = data.get("event", "unknown")
        print(f"[sub:{name}] received: {event}")
        worker.call({"function_id": "state::set", "payload": {
                "scope": "submissions",
                "key": f"{name}_{int(time.time()*1000)}",
                "value": {"subscriber": name, "event": event, "data": data.get("data")},
            }, "action": CallAction.Void()})
        return {"ok": True, "subscriber": name}
    return handler

for name in ["email", "sms", "push"]:
    fid = f"broadcaster::sub_{name}"
    worker.register_function(fid, make_subscriber(name))
    _obs = worker.observe({"function_id": "broadcaster::event"}, fid)
    _obs.ready(timeout=30)

# ── publisher: call this to broadcast ────────────────────────────────────

def publish(payload: dict) -> dict:
    """Call this to broadcast an event to all subscribers."""
    event = payload.get("event", "unknown")
    data = payload.get("data", {})
    print(f"[publisher] broadcasting: {event}")
    worker.call({"function_id": "broadcaster::event", "payload": {"event": event, "data": data}, "action": CallAction.Void()})
    return {"ok": True, "event": event, "subscribers": 3}

worker.register_function("broadcaster::publish", publish)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("broadcaster: 3 subscribers (email, sms, push) observing broadcaster::event")
    print('  iii call broadcaster::publish --json \'{"event":"user.signup","data":{"user":"alice"}}\'')
    threading.Event().wait()
