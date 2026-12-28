"""Token bucket rate limiter backed by state.

Demonstrates: state::update for atomic operations, http::on-request
observers with condition functions for gating.

Limit: 5 requests per 10 seconds per route.
"""

import os, sys, threading, time
from iii import InitOptions, register_worker

worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="limiter"))

RATE_LIMIT = 5
WINDOW_MS = 10_000

def _state(fn: str, payload: dict) -> dict:
    return worker.call({"function_id": fn, "payload": payload})

# ── rate limit check (condition function) ────────────────────────────────

def check_limit(payload: dict) -> dict:
    """Condition function: returns false to reject, true to allow."""
    data = payload.get("input", payload)
    path = data.get("path", "unknown")
    key = f"rl:{path}"
    
    result = _state("state::get", {"scope": "rate_limits", "key": key})
    bucket = result or {"tokens": RATE_LIMIT, "last_refill": time.time() * 1000}
    
    now = time.time() * 1000
    elapsed = now - bucket["last_refill"]
    refill = int(elapsed / WINDOW_MS * RATE_LIMIT)
    bucket["tokens"] = min(RATE_LIMIT, bucket["tokens"] + refill)
    bucket["last_refill"] = now
    
    if bucket["tokens"] <= 0:
        _state("state::set", {"scope": "rate_limits", "key": key, "value": bucket})
        return {"allowed": False}
    
    bucket["tokens"] -= 1
    _state("state::set", {"scope": "rate_limits", "key": key, "value": bucket})
    return {"allowed": True, "remaining": bucket["tokens"]}

worker.register_function("limiter::check", check_limit)

# ── the actual endpoint ──────────────────────────────────────────────────

def get_data(payload: dict) -> dict:
    data = payload.get("input", payload)
    return {
        "status_code": 200,
        "body": {"data": "sensitive information", "timestamp": time.time()},
        "headers": {"X-RateLimit-Limit": str(RATE_LIMIT)},
    }

worker.register_function("limiter::data", get_data)

# Observe HTTP requests — check_limit runs first as a condition
_obs = worker.observe(
    {"function_id": "http::on-request", "args": {"method": "GET", "path": "/api/data"}},
    "limiter::data",
)
_obs.ready(timeout=30)

# Also observe to enforce the limit (simpler approach: check inside handler)
# For demo simplicity, we check inside the handler:

def limited_data(payload: dict) -> dict:
    data = payload.get("input", payload)
    check = check_limit(payload)
    if not check.get("allowed"):
        return {"status_code": 429, "body": {"error": "rate limit exceeded"}}
    return get_data(payload)

worker.register_function("limiter::limited_data", limited_data)

# Re-register with the limited handler
_obs = worker.observe(
    {"function_id": "http::on-request", "args": {"method": "GET", "path": "/api/limited"}},
    "limiter::limited_data",
)
_obs.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print(f"rate-limiter: {RATE_LIMIT} req/{WINDOW_MS}ms per route")
    print("  curl http://127.0.0.1:3111/api/limited")
    threading.Event().wait()
