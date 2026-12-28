"""Circuit breaker backed by state."""
import os, sys, threading, time
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="breaker"))
FAILURE_THRESHOLD = 3
TIMEOUT_MS = 30_000

def _state(fn, p): return worker.call({"function_id": fn, "payload": p})

def get_status():
    r = _state("state::get", {"scope": "circuit", "key": "flaky_service"})
    return r or {"state": "closed", "failures": 0, "opened_at": 0}

def set_status(s): _state("state::set", {"scope": "circuit", "key": "flaky_service", "value": s})

def call_service(payload):
    data = payload.get("input", payload)
    status = get_status()
    now = time.time() * 1000
    if status["state"] == "open":
        if now - status["opened_at"] > TIMEOUT_MS:
            status["state"] = "half_open"
            set_status(status)
        else:
            return {"status_code": 503, "body": {"error": "circuit open"}}
    try:
        if status.get("simulate_failure"):
            raise Exception("downstream unavailable")
        result = {"data": "success", "at": time.time()}
        if status["state"] == "half_open":
            status["state"] = "closed"; status["failures"] = 0; set_status(status)
        return {"status_code": 200, "body": result}
    except Exception:
        status["failures"] += 1
        if status["failures"] >= FAILURE_THRESHOLD:
            status["state"] = "open"; status["opened_at"] = now
        set_status(status)
        return {"status_code": 503, "body": {"error": "service unavailable", "failures": status["failures"]}}

def simulate_failure(payload):
    s = get_status(); s["simulate_failure"] = True; set_status(s)
    return {"ok": True, "message": "next call will fail"}

def reset(payload):
    set_status({"state": "closed", "failures": 0, "opened_at": 0})
    return {"ok": True}

worker.register_function("breaker::call", call_service)
worker.register_function("breaker::simulate_failure", simulate_failure)
worker.register_function("breaker::reset", reset)
_obs = worker.observe({"function_id": "http::on-request", "args": {"method": "GET", "path": "/api/flaky"}}, "breaker::call")
_obs.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print(f"circuit-breaker: threshold={FAILURE_THRESHOLD}, timeout={TIMEOUT_MS}ms")
    threading.Event().wait()
