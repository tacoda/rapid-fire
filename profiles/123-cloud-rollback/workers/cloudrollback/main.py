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
def semantics(payload):
    return {"status_code": 200, "body": {
        "preserved": ["state:: data (all scopes/keys)", "queue contents + in-flight jobs", "published package:// artifacts", "logs and traces"],
        "reverted": ["worker versions in the compose", "config versions", "env keys added by the newer deploy"],
        "targets": "only Ready deployments are rollback targets",
        "pin_instead": "iii cloud deploy --commit <good-sha>"}}
worker.register_function("cloudrollback::run", run)
worker.register_function("cloudrollback::semantics", semantics)
for m, p_, f in [("POST", "/cloudrollback/run", "cloudrollback::run"), ("GET", "/cloudrollback/semantics", "cloudrollback::semantics")]:
    o = worker.observe({"function_id": "http::on-request", "args": {"method": m, "path": p_}}, f)
    o.ready(timeout=30)
if __name__ == "__main__":
    print("cloudrollback worker: iii Cloud Rollback")
    threading.Event().wait()
