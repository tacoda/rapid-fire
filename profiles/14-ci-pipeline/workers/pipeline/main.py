"""CI pipeline: commit → build → test → deploy, all through the queue.

Demonstrates: queue (stage coordination) + shell (run commands) +
state (pipeline status). Each stage is a queue consumer; a stage
publishes to the next stage's topic on success.

Stages:
  ci.build   → runs 'make build' (or echo)
  ci.test    → runs 'make test'  (or echo)
  ci.deploy  → runs 'make deploy' (or echo)

Try:
  iii call pipeline::trigger --json '{"repo":"my-app","branch":"main","commit":"abc123"}'

  # Watch status:
  iii call state::get --json '{"scope":"ci","key":"abc123"}'
"""

import os
import sys
import threading
import uuid
from datetime import datetime, timezone

from iii import CallAction, InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="pipeline"),
)

WORK_DIR = os.environ.get("CI_WORK_DIR", "./data/ci")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _set_status(run_id: str, stage: str, status: str, detail: str = ""):
    worker.call({"function_id": "state::set", "payload": {
            "scope": "ci",
            "key": run_id,
            "value": {
                "run_id": run_id,
                "stage": stage,
                "status": status,
                "detail": detail,
                "updated_at": _now(),
            },
        }, "action": CallAction.Void()})


def _publish(topic: str, data: dict):
    worker.call({"function_id": "iii::durable::publish", "payload": {"topic": topic, "data": data}, "action": CallAction.Void()})


def _run_shell(command: str) -> dict:
    return worker.call({"function_id": "shell::exec", "payload": {"command": command, "timeout_ms": 30000}})


# ── stage handlers ──────────────────────────────────────────────────────────


def trigger(payload: dict) -> dict:
    """Entry point: start a new CI run."""
    run_id = str(uuid.uuid4())[:8]
    run = {
        "run_id": run_id,
        "repo": payload.get("repo", "unknown"),
        "branch": payload.get("branch", "main"),
        "commit": payload.get("commit", "HEAD"),
        "started_at": _now(),
    }
    _set_status(run_id, "triggered", "pending")
    _publish("ci.build", run)
    return {"ok": True, "run_id": run_id}


def build(payload: dict) -> dict:
    data = payload.get("data", payload)
    run_id = data["run_id"]
    _set_status(run_id, "build", "running")
    print(f"[ci:build] {run_id} — building {data['repo']}@{data['commit']}")

    # In a real system: git clone, npm install, make build, etc.
    result = _run_shell(f"echo 'Building {data['repo']} at {data['commit']}' && sleep 1")

    if result.get("exit_code", 0) != 0:
        _set_status(run_id, "build", "failed", result.get("stderr", ""))
        return {"ok": False, "stage": "build"}

    _set_status(run_id, "build", "passed")
    _publish("ci.test", data)
    return {"ok": True, "stage": "build"}


def test(payload: dict) -> dict:
    data = payload.get("data", payload)
    run_id = data["run_id"]
    _set_status(run_id, "test", "running")
    print(f"[ci:test] {run_id} — running tests")

    result = _run_shell("echo 'Running tests...' && sleep 1 && echo 'All tests passed'")

    if result.get("exit_code", 0) != 0:
        _set_status(run_id, "test", "failed", result.get("stderr", ""))
        return {"ok": False, "stage": "test"}

    _set_status(run_id, "test", "passed")
    _publish("ci.deploy", data)
    return {"ok": True, "stage": "test"}


def deploy(payload: dict) -> dict:
    data = payload.get("data", payload)
    run_id = data["run_id"]
    _set_status(run_id, "deploy", "running")
    print(f"[ci:deploy] {run_id} — deploying")

    result = _run_shell(f"echo 'Deploying {data['repo']} to production' && sleep 1")

    if result.get("exit_code", 0) != 0:
        _set_status(run_id, "deploy", "failed", result.get("stderr", ""))
        return {"ok": False, "stage": "deploy"}

    _set_status(run_id, "deploy", "passed")
    print(f"[ci:deploy] {run_id} — done!")
    return {"ok": True, "stage": "deploy"}


# ── register ────────────────────────────────────────────────────────────────

worker.register_function("pipeline::trigger", trigger)
worker.register_function("pipeline::build", build)
worker.register_function("pipeline::test", test)
worker.register_function("pipeline::deploy", deploy)

_obs = worker.observe(
    {"function_id": "queue::on-message", "args": {"topic": "ci.build"}},
    "pipeline::build",
)
_obs.ready(timeout=30)
_obs = worker.observe(
    {"function_id": "queue::on-message", "args": {"topic": "ci.test"}},
    "pipeline::test",
)
_obs.ready(timeout=30)
_obs = worker.observe(
    {"function_id": "queue::on-message", "args": {"topic": "ci.deploy"}},
    "pipeline::deploy",
)
_obs.ready(timeout=30)


if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("ci pipeline: trigger → build → test → deploy")
    print("  iii call pipeline::trigger --json '{\"repo\":\"my-app\",\"commit\":\"abc123\"}'")
    threading.Event().wait()
