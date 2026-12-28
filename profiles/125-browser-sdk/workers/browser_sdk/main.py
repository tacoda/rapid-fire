"""Browser Worker and SDK — Shared Chromium worker + browser JS SDK for engine from the browser"""
import os, sys, threading
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="browser_sdk"))
def info(payload):
    return {"status_code": 200, "body": {"product": "Browser Worker and SDK", "note": "see README for usage"}}
worker.register_function("browser_sdk::info", info)
o = worker.observe({"function_id": "http::on-request", "args": {"method": "GET", "path": "/browser_sdk"}}, "browser_sdk::info")
o.ready(timeout=30)
if __name__ == "__main__":
    print("browser_sdk: Browser Worker and SDK")
    threading.Event().wait()
