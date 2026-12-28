"""Scheduled batch processor."""
import os, sys, threading, time, uuid
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="batch"))

def _state(fn, p): return worker.call({"function_id": fn, "payload": p})

def add_item(payload):
    item = payload.get("item", "unknown")
    r = _state("state::get", {"scope": "batch_items", "key": "pending"})
    items = r or []
    items.append({"item": item, "added_at": time.time()})
    _state("state::set", {"scope": "batch_items", "key": "pending", "value": items})
    return {"ok": True, "pending": len(items)}

def process_batch(payload):
    data = payload.get("input", payload)
    r = _state("state::get", {"scope": "batch_items", "key": "pending"})
    items = r or []
    if not items:
        return {"ok": True, "processed": 0}
    batch_id = str(uuid.uuid4())[:8]
    print(f"[batch] processing {len(items)} items as batch {batch_id}")
    _state("state::set", {"scope": "batches", "key": batch_id, "value": {"items": items, "status": "processing", "started_at": time.time()}})
    time.sleep(1)
    _state("state::set", {"scope": "batches", "key": batch_id, "value": {"items": items, "status": "completed", "completed_at": time.time()}})
    _state("state::set", {"scope": "batch_items", "key": "pending", "value": []})
    return {"ok": True, "batch_id": batch_id, "processed": len(items)}

worker.register_function("batch::add", add_item)
worker.register_function("batch::process", process_batch)
_obs = worker.observe({"function_id": "cron::on-tick", "args": {"expression": "*/30 * * * * *"}}, "batch::process")
_obs.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("batch-processor: cron every 30s")
    threading.Event().wait()
