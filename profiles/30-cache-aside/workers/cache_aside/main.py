"""Cache-aside pattern with TTL backed by state.

Demonstrates: using state as a cache with manual TTL management.
Check cache → on miss compute + store → on hit return cached.
"""

import os, sys, threading, time
from iii import InitOptions, register_worker

worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="cache"))

TTL_MS = 30_000  # 30 seconds

def _state(fn: str, payload: dict) -> dict:
    return worker.call({"function_id": fn, "payload": payload})

def expensive_computation() -> dict:
    """Simulate an expensive operation."""
    time.sleep(2)  # 2 seconds of "work"
    return {"result": "expensive data", "computed_at": time.time()}

def get_cached(payload: dict) -> dict:
    """HTTP handler with cache-aside logic."""
    data = payload.get("input", payload)
    key = data.get("path", "/expensive").replace("/", "_")
    
    # Check cache
    result = _state("state::get", {"scope": "cache", "key": key})
    cached = result
    
    if cached:
        age = (time.time() * 1000) - cached.get("cached_at", 0)
        if age < TTL_MS:
            print(f"[cache] HIT: {key} (age: {age}ms)")
            return {
                "status_code": 200,
                "body": {**cached["data"], "cache": "hit", "age_ms": age},
                "headers": {"X-Cache": "HIT"},
            }
    
    # Cache miss — compute
    print(f"[cache] MISS: {key}")
    data_result = expensive_computation()
    
    # Store in cache
    _state("state::set", {
        "scope": "cache",
        "key": key,
        "value": {"data": data_result, "cached_at": time.time() * 1000},
    })
    
    return {
        "status_code": 200,
        "body": {**data_result, "cache": "miss"},
        "headers": {"X-Cache": "MISS"},
    }

def invalidate(payload: dict) -> dict:
    """Invalidate a cache entry."""
    key = payload.get("key", "").replace("/", "_")
    _state("state::delete", {"scope": "cache", "key": key})
    return {"ok": True, "invalidated": key}

worker.register_function("cache::get", get_cached)
worker.register_function("cache::invalidate", invalidate)

_obs = worker.observe(
    {"function_id": "http::on-request", "args": {"method": "GET", "path": "/expensive"}},
    "cache::get",
)
_obs.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print(f"cache-aside: TTL={TTL_MS}ms")
    print("  curl http://127.0.0.1:3111/expensive")
    print('  iii call cache::invalidate --json \'{"key":"expensive"}\'')
    threading.Event().wait()
