"""Python Worker SDK — reference implementation."""
import os, sys, threading
from iii import InitOptions, register_worker, CallAction
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="py_sdk"))
def handler(payload: dict) -> dict:
    return {"echo": payload, "worker": "py_sdk"}
def event_handler(event: dict) -> dict:
    return {"ok": True}
worker.register_function("py_sdk::handler", handler)
obs = worker.observe({"function_id": "queue::on-message", "args": {"topic": "events"}}, "py_sdk::event_handler", {"id": "py-sdk-events"})
obs.ready(timeout=30)
if __name__ == "__main__":
    print("py_sdk worker: reference Python SDK")
    threading.Event().wait()
