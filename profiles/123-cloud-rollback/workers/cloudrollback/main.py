"""iii Cloud Rollback — rollback semantics, what is preserved vs reverted.

iii cloud commands demonstrated in this profile's README:
  iii cloud login / logout / whoami / deploy / rollback
"""
import os, sys, threading, subprocess, json
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="cloudrollback"))
def run(payload):
    """Run an iii cloud CLI command and return its output (demo)."""
    body = payload.get("body", {})
    cmd = body.get("command", "iii cloud whoami")
    return {"status_code": 200, "body": {"command": cmd, "note": "see README for real usage"}}
worker.register_function("cloudrollback::run", run)
o = worker.observe({"function_id": "http::on-request", "args": {"method": "POST", "path": "/cloudrollback/run"}}, "cloudrollback::run")
o.ready(timeout=30)
if __name__ == "__main__":
    print("cloudrollback worker: iii Cloud Rollback")
    threading.Event().wait()
