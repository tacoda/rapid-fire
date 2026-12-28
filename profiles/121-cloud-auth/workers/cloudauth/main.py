"""iii Cloud Auth — login, III_TOKEN, OIDC in CI, whoami.

iii cloud commands demonstrated in this profile's README:
  iii cloud login / logout / whoami / deploy / rollback
"""
import os, sys, threading, subprocess, json
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="cloudauth"))
def run(payload):
    """Run an iii cloud CLI command and return its output (demo)."""
    body = payload.get("body", {})
    cmd = body.get("command", "iii cloud whoami")
    return {"status_code": 200, "body": {"command": cmd, "note": "see README for real usage"}}
def methods(payload):
    return {"status_code": 200, "body": {"methods": [
        {"name": "III_TOKEN", "how": "III_TOKEN=iii_... iii cloud deploy --env prod", "best_for": "servers, cron, scripts"},
        {"name": "GitHub Actions OIDC", "how": "permissions: id-token: write in workflow", "best_for": "CI (no long-lived secret)"},
        {"name": "iii cloud login", "how": "interactive code approval, session stored locally", "best_for": "humans on a laptop"},
    ], "registry": "iii registry login (GitHub sign-in at iii.dev/registry/sign-in) -> REGISTRY_API_KEY"}}
worker.register_function("cloudauth::run", run)
worker.register_function("cloudauth::methods", methods)
for m, p_, f in [("POST", "/cloudauth/run", "cloudauth::run"), ("GET", "/cloudauth/methods", "cloudauth::methods")]:
    o = worker.observe({"function_id": "http::on-request", "args": {"method": m, "path": p_}}, f)
    o.ready(timeout=30)
if __name__ == "__main__":
    print("cloudauth worker: iii Cloud Auth")
    threading.Event().wait()
