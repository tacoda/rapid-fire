"""Testing your workers (practice) — a tiny test harness as a iii worker.

Patterns: call functions and assert on results, assert on state, drive HTTP
routes, run everything as a suite. In real projects these run in CI (profile 14).
"""
import os, sys, threading, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker

worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="tester"))

def _s(fn, p):
    return worker.call({"function_id": fn, "payload": p})

SCOPE = "tester:state"

def check_state_roundtrip(payload):
    rid = str(uuid.uuid4())[:8]
    val = {"probe": rid, "at": datetime.now(timezone.utc).isoformat()}
    _s("state::set", {"scope": SCOPE, "key": rid, "value": val})
    got = _s("state::get", {"scope": SCOPE, "key": rid})
    ok = bool(got) and got.get("probe") == rid
    return {"name": "state_roundtrip", "pass": ok, "detail": got}

def check_state_list(payload):
    keys = _s("state::list_keys", {"scope": SCOPE})
    ks = keys.get("keys", []) if isinstance(keys, dict) else []
    return {"name": "state_list_keys", "pass": isinstance(ks, list), "detail": {"count": len(ks)}}

def check_self_call(payload):
    res = worker.call({"function_id": "tester::ping", "payload": {"n": 41}})
    ok = bool(res) and res.get("n") == 42
    return {"name": "function_self_call", "pass": ok, "detail": res}

def ping(payload):
    return {"n": payload.get("n", 0) + 1}

def check(payload):
    name = payload.get("body", {}).get("name", "state_roundtrip")
    fn = {"state_roundtrip": check_state_roundtrip,
          "state_list_keys": check_state_list,
          "function_self_call": check_self_call}[name]
    r = fn(payload)
    return {"status_code": 200, "body": r}

def suite(payload):
    results = [check_state_roundtrip(payload), check_state_list(payload), check_self_call(payload)]
    passed = sum(1 for r in results if r["pass"])
    return {"status_code": 200, "body": {"passed": passed, "failed": len(results) - passed,
                                          "results": results}}

worker.register_function("tester::ping", ping)
worker.register_function("tester::check", check)
worker.register_function("tester::suite", suite)
for m, p, f in [("GET", "/tester/run", "tester::suite"),
                ("POST", "/tester/check", "tester::check")]:
    o = worker.observe({"function_id": "http::on-request", "args": {"method": m, "path": p}}, f)
    o.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("tester worker: registered tester::ping, tester::check, tester::suite")
    threading.Event().wait()
