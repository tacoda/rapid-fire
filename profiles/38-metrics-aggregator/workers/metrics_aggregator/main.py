"""Metrics collection and aggregation.

Demonstrates: HTTP observer for /metrics endpoint + cron observer for
periodic aggregation + state worker for counter/gauge storage.

Note: state::list returns VALUES only (keys are lost). Use state::list_keys
+ state::get to iterate over keys, or store related data under a single key.
"""
import os, sys, threading, time
from iii import InitOptions, register_worker

worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="metrics"))

def _state(fn, p): return worker.call({"function_id": fn, "payload": p})

def _list_scope(scope):
    """List all key-value pairs in a scope using list_keys + get pattern."""
    keys_result = _state("state::list_keys", {"scope": scope})
    keys = keys_result.get("keys", []) if isinstance(keys_result, dict) else []
    result = {}
    for key in keys:
        val = _state("state::get", {"scope": scope, "key": key})
        result[key] = val
    return result

def counter(payload):
    name = payload.get("name", "unknown")
    value = payload.get("value", 1)
    r = _state("state::get", {"scope": "counters", "key": name})
    current = r or 0
    _state("state::set", {"scope": "counters", "key": name, "value": current + value})
    return {"ok": True, "name": name, "value": current + value}

def gauge(payload):
    name = payload.get("name", "unknown")
    value = payload.get("value", 0)
    _state("state::set", {"scope": "gauges", "key": name, "value": {"value": value, "at": time.time()}})
    return {"ok": True, "name": name, "value": value}

def scrape(payload):
    counters = _list_scope("counters")
    gauges = _list_scope("gauges")
    lines = []
    for k, v in counters.items():
        lines.append(f"counter_{k} {v}")
    for k, v in gauges.items():
        val = v.get("value", 0) if isinstance(v, dict) else v
        lines.append(f"gauge_{k} {val}")
    return {"status_code": 200, "body": {"metrics": lines}, "headers": {"Content-Type": "text/plain"}}

def aggregate(payload):
    counters = _list_scope("counters")
    total = sum(v for v in counters.values() if isinstance(v, (int, float)))
    _state("state::set", {"scope": "aggregates", "key": f"total_{int(time.time())}", "value": {"total_requests": total, "at": time.time()}})
    return {"ok": True, "total": total}

worker.register_function("metrics::counter", counter)
worker.register_function("metrics::gauge", gauge)
worker.register_function("metrics::scrape", scrape)
worker.register_function("metrics::aggregate", aggregate)

_obs1 = worker.observe({"function_id": "http::on-request", "args": {"method": "GET", "path": "/metrics"}}, "metrics::scrape")
_obs1.ready(timeout=30)
_obs2 = worker.observe({"function_id": "cron::on-tick", "args": {"expression": "0 * * * * *"}}, "metrics::aggregate")
_obs2.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("metrics-aggregator: counters, gauges, /metrics endpoint")
    threading.Event().wait()
