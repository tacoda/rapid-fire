"""Runtime feature flags backed by state."""
import os, sys, threading, time, hashlib
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="flags"))

def _state(fn, p): return worker.call({"function_id": fn, "payload": p})

def is_enabled(flag, user_id="anonymous"):
    r = _state("state::get", {"scope": "flags", "key": flag})
    config = r
    if not config or not config.get("enabled"):
        return False
    pct = config.get("percentage", 100)
    if pct >= 100:
        return True
    h = int(hashlib.md5(f"{flag}:{user_id}".encode()).hexdigest(), 16)
    return (h % 100) < pct

def set_flag(payload):
    flag = payload.get("flag")
    enabled = payload.get("enabled", False)
    percentage = payload.get("percentage", 100)
    _state("state::set", {"scope": "flags", "key": flag, "value": {"enabled": enabled, "percentage": percentage}})
    return {"ok": True, "flag": flag, "enabled": enabled, "percentage": percentage}

def list_flags(payload):
    r = _state("state::list", {"scope": "flags"})
    return {"flags": r.get("values", {})}

def new_feature(payload):
    data = payload.get("input", payload)
    uid = data.get("query_params", {}).get("user", "anonymous")
    if not is_enabled("new_feature", uid):
        return {"status_code": 404, "body": {"error": "not found"}}
    return {"status_code": 200, "body": {"feature": "new_feature", "message": "You have access!"}}

def beta_feature(payload):
    data = payload.get("input", payload)
    uid = data.get("query_params", {}).get("user", "anonymous")
    if not is_enabled("beta_feature", uid):
        return {"status_code": 404, "body": {"error": "not found"}}
    return {"status_code": 200, "body": {"feature": "beta_feature", "message": "Beta access granted!"}}

worker.register_function("flags::set", set_flag)
worker.register_function("flags::list", list_flags)
worker.register_function("flags::new_feature", new_feature)
worker.register_function("flags::beta_feature", beta_feature)
_obs = worker.observe({"function_id": "http::on-request", "args": {"method": "GET", "path": "/new-feature"}}, "flags::new_feature")
_obs.ready(timeout=30)
_obs = worker.observe({"function_id": "http::on-request", "args": {"method": "GET", "path": "/beta-feature"}}, "flags::beta_feature")
_obs.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("feature-flags: /new-feature, /beta-feature")
    threading.Event().wait()
