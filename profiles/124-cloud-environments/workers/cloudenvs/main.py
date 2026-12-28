"""Cloud Environments — multi-env, --env flag, machine groups, config versions.

iii cloud commands demonstrated in this profile's README:
  iii cloud login / logout / whoami / deploy / rollback
"""
import os, sys, threading, subprocess, json
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="cloudenvs"))
def run(payload):
    """Run an iii cloud CLI command and return its output (demo)."""
    body = payload.get("body", {})
    cmd = body.get("command", "iii cloud whoami")
    return {"status_code": 200, "body": {"command": cmd, "note": "see README for real usage"}}
worker.register_function("cloudenvs::run", run)
o = worker.observe({"function_id": "http::on-request", "args": {"method": "POST", "path": "/cloudenvs/run"}}, "cloudenvs::run")
o.ready(timeout=30)
if __name__ == "__main__":
    print("cloudenvs worker: Cloud Environments")
    threading.Event().wait()
