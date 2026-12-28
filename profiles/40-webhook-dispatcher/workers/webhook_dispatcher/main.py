"""Reliable webhook dispatcher with retries."""
import os, sys, threading, time, uuid
from iii import CallAction, InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="dispatcher"))

def _state(fn, p): return worker.call({"function_id": fn, "payload": p})

def register_endpoint(payload):
    url = payload.get("url")
    event = payload.get("event")
    ep_id = str(uuid.uuid4())[:8]
    _state("state::set", {"scope": "endpoints", "key": ep_id, "value": {"url": url, "event": event, "registered_at": time.time()}})
    return {"ok": True, "endpoint_id": ep_id}

def dispatch(payload):
    event = payload.get("event")
    data = payload.get("data", {})
    r = _state("state::list", {"scope": "endpoints"})
    endpoints = r.get("values", {})
    matching = [ep for ep in (endpoints.values() if isinstance(endpoints, dict) else []) if ep.get("event") == event]
    for ep in matching:
        delivery_id = str(uuid.uuid4())[:8]
        worker.call({"function_id": "iii::durable::publish", "payload": {"topic": "webhooks", "data": {"delivery_id": delivery_id, "url": ep["url"], "event": event, "data": data}}, "action": CallAction.Void()})
    return {"ok": True, "dispatched": len(matching)}

def deliver(payload):
    data = payload.get("input", payload)
    delivery_id = data.get("delivery_id")
    url = data.get("url")
    print(f"[dispatcher] delivering {delivery_id} to {url}")
    if "fail" in url:
        raise Exception("delivery failed — queue will retry")
    _state("state::set", {"scope": "deliveries", "key": delivery_id, "value": {"url": url, "status": "delivered", "at": time.time()}})
    return {"ok": True}

def list_deliveries(payload):
    r = _state("state::list", {"scope": "deliveries"})
    return {"deliveries": r.get("values", {})}

worker.register_function("dispatcher::register", register_endpoint)
worker.register_function("dispatcher::dispatch", dispatch)
worker.register_function("dispatcher::deliver", deliver)
worker.register_function("dispatcher::list", list_deliveries)
_obs = worker.observe({"function_id": "queue::on-message", "args": {"topic": "webhooks"}}, "dispatcher::deliver")
_obs.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("webhook-dispatcher: register endpoints, dispatch events")
    threading.Event().wait()
