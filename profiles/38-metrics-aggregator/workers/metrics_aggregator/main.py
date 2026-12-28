"""Metrics collection and aggregation."""
import os, sys, threading, time
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="metrics"))

def _state(fn, p): return worker.call({"function_id": fn, "payload": p})

def counter(payload):
    name = payload.get("name")
    value = payload.get("value", 1)
    r = _state("state::get", {"scope": "counters", "key": name})
    current = r.get("value") or 0
    _state("state::set", {"scope": "counters", "key": name, "value": current + value})
    return {"ok": True, "name": name, "value": current + value}

def gauge(payload):
    name = payload.get("name")
    value = payload.get("value", 0)
    _state("state::set", {"scope": "gauges", "key": name, "value": {"value": value, "at": time.time()}})
    return {"ok": True, "name": name, "value": value}

def scrape(payload):
    counters = _state("state::list", {"scope": "counters"}).get("values", {})
    gauges = _state("state::list", {"scope": "gauges"}).get("values", {})
    lines = []
    for k, v in (counters.items() if isinstance(counters, dict) else []):
        lines.append(f"counter_{k} {v}")
    for k, v in (gauges.items() if isinstance(gauges, dict) else []):
        lines.append(f"gauge_{k} {v.get('value', 0)}")
    return {"status_code": 200, "body": {"metrics": lines}, "headers": {"Content-Type": "text/plain"}}

def aggregate(payload):
    data = payload.get("input", payload)
    counters = _state("state::list", {"scope": "counters"}).get("values", {})
    total = sum(counters.values()) if isinstance(counters, dict) else 0
    _state("state::set", {"scope": "aggregates", "key": f"total_{int(time.time())}", "value": {"total_requests": total, "at": time.time()}})
    return {"ok": True}

worker.register_function("metrics::counter", counter)
worker.register_function("metrics::gauge", gauge)
worker.register_function("metrics::scrape", scrape)
worker.register_function("metrics::aggregate", aggregate)
worker.observe({"function_id": "http::on-request", "args": {"method": "GET", "path": "/metrics"}}, "metrics::scrape")
worker.observe({"function_id": "cron::on-tick", "args": {"expression": "0 * * * * *"}}, "metrics::aggregate")

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("metrics-aggregator: counters, gauges, /metrics endpoint")
    threading.Event().wait()
