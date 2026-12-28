"""Registry Browser — Browsing workers.iii.dev, searching functions, installing packages"""
import os, sys, threading
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="registry_browser"))
def info(payload):
    return {"status_code": 200, "body": {"product": "Registry Browser", "note": "see README for usage"}}
worker.register_function("registry_browser::info", info)
o = worker.observe({"function_id": "http::on-request", "args": {"method": "GET", "path": "/registry_browser"}}, "registry_browser::info")
o.ready(timeout=30)
if __name__ == "__main__":
    print("registry_browser: Registry Browser")
    threading.Event().wait()
