"""iii Cloud Deploy — deploy folder or commit, .iiicloudignore, CI-built envs.

iii cloud commands demonstrated in this profile's README:
  iii cloud login / logout / whoami / deploy / rollback
"""
import os, sys, threading, subprocess, json
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="clouddeploy"))
def run(payload):
    """Run an iii cloud CLI command and return its output (demo)."""
    body = payload.get("body", {})
    cmd = body.get("command", "iii cloud whoami")
    return {"status_code": 200, "body": {"command": cmd, "note": "see README for real usage"}}
WORKFLOW = """
name: deliver
on:
  push:
    branches: [main]
jobs:
  deliver:
    runs-on: ubuntu-latest
    permissions:
      id-token: write
    steps:
      - uses: actions/checkout@v4
      - run: curl -fsSL https://iii.dev/install.sh | sh
      - run: iii build --publish .
      - run: iii cloud deploy --commit ${{ github.sha }} --env prod
      - if: failure()
        run: iii cloud rollback
"""
def pipeline(payload):
    return {"status_code": 200, "body": {"file": ".github/workflows/deliver.yml", "yaml": WORKFLOW.strip(),
        "steps": ["checkout", "install iii", "iii build --publish (prebuilt env)", "iii cloud deploy --commit <sha> --env prod", "rollback on failure"]}}
worker.register_function("clouddeploy::run", run)
worker.register_function("delivery::pipeline", pipeline)
for m, p_, f in [("POST", "/clouddeploy/run", "clouddeploy::run"), ("GET", "/delivery/pipeline", "delivery::pipeline")]:
    o = worker.observe({"function_id": "http::on-request", "args": {"method": m, "path": p_}}, f)
    o.ready(timeout=30)
if __name__ == "__main__":
    print("clouddeploy worker: iii Cloud Deploy")
    threading.Event().wait()
