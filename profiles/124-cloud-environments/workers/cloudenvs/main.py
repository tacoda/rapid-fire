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
def plan(payload):
    return {"status_code": 200, "body": {
        "environments": ["dev", "staging", "prod"],
        "per_env_keys": "iii cloud deploy . --env prod --env MISTRAL_API_KEY=$MISTRAL_API_KEY",
        "machine_groups": "prod = 3 machines, staging = 1",
        "promote": "SHA=$(git rev-parse HEAD); iii cloud deploy --commit $SHA --env staging && iii cloud deploy --commit $SHA --env prod"}}
worker.register_function("cloudenvs::run", run)
worker.register_function("cloudenvs::plan", plan)
for m, p_, f in [("POST", "/cloudenvs/run", "cloudenvs::run"), ("GET", "/cloudenvs/plan", "cloudenvs::plan")]:
    o = worker.observe({"function_id": "http::on-request", "args": {"method": m, "path": p_}}, f)
    o.ready(timeout=30)
if __name__ == "__main__":
    print("cloudenvs worker: Cloud Environments")
    threading.Event().wait()
