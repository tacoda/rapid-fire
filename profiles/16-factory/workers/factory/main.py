"""Agentic factory: issue → plan → worktree → implement → test → PR → approve → merge.

Demonstrates the full hybrid agentic/non-agentic pipeline:
  - Non-agentic: queue routing, state tracking, worktree management
  - Agentic: planning, implementation, testing (harness turns)
  - Human gate: approval before merge

Try:
  iii call factory::submit --json '{
    "repo": "my-app",
    "issue": "Add a health check endpoint"
  }'

  # Check status:
  iii call factory::status --json '{}'
  iii call approval::list-pending --json '{}'
"""

import os
import sys
import threading
import uuid
from datetime import datetime, timezone

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="factory"),
)

REPOS_DIR = os.environ.get("FACTORY_REPOS", "./data/repos")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _set_job(job_id: str, job: dict):
    job["updated_at"] = _now()
    worker.trigger(
        function_id="state::set",
        payload={"scope": "factory_jobs", "key": job_id, "value": job},
        action="void",
    )


def _get_job(job_id: str) -> dict:
    r = worker.trigger(
        function_id="state::get",
        payload={"scope": "factory_jobs", "key": job_id},
    )
    return r.get("value") or {}


def _publish(topic: str, data: dict):
    worker.trigger(
        function_id="iii::durable::publish",
        payload={"queue": topic, "data": data},
        action="void",
    )


# ── entry point ─────────────────────────────────────────────────────────────


def submit(payload: dict) -> dict:
    """Submit a new factory job."""
    job_id = str(uuid.uuid4())[:8]
    job = {
        "job_id": job_id,
        "repo": payload.get("repo", "unknown"),
        "issue": payload.get("issue", ""),
        "status": "queued",
        "stage": "submitted",
        "history": [{"event": "submitted", "at": _now()}],
        "created_at": _now(),
    }
    _set_job(job_id, job)
    _publish("factory.plan", job)
    print(f"[factory] job {job_id} submitted: {job['issue']}")
    return {"ok": True, "job_id": job_id}


def status(payload: dict) -> dict:
    result = worker.trigger(
        function_id="state::list",
        payload={"scope": "factory_jobs"},
    )
    return {"jobs": result.get("values", [])}


# ── stage: plan ─────────────────────────────────────────────────────────────


def plan(payload: dict) -> dict:
    data = payload.get("data", payload)
    job_id = data["job_id"]
    job = _get_job(job_id)
    job["status"] = "planning"
    job["stage"] = "plan"
    job["history"].append({"event": "planning started", "at": _now()})
    _set_job(job_id, job)

    print(f"[factory:plan] {job_id} — agent planning: {job['issue']}")

    # Start an agent turn to create a plan
    worker.trigger(
        function_id="harness::send",
        payload={
            "session_id": f"factory_{job_id}_plan",
            "message": (
                f"Create a implementation plan for this issue: {job['issue']}\n"
                f"Repo: {job['repo']}\n"
                "Output a numbered list of steps. Be concise."
            ),
            "options": {"max_turns": 5},
        },
        action="void",
    )

    # In a real system, we'd wait for the turn to complete and parse the plan.
    # For the demo, we simulate a plan and move to implementation.
    job["plan"] = [
        "1. Create a worktree for the change",
        "2. Implement the feature",
        "3. Run tests",
        "4. Open a PR",
    ]
    job["status"] = "planned"
    job["stage"] = "implement"
    job["history"].append({"event": "plan created", "at": _now()})
    _set_job(job_id, job)
    _publish("factory.implement", job)
    return {"ok": True, "job_id": job_id, "stage": "plan"}


# ── stage: implement ────────────────────────────────────────────────────────


def implement(payload: dict) -> dict:
    data = payload.get("data", payload)
    job_id = data["job_id"]
    job = _get_job(job_id)
    job["status"] = "implementing"
    job["stage"] = "implement"
    job["history"].append({"event": "implementation started", "at": _now()})
    _set_job(job_id, job)

    print(f"[factory:implement] {job_id} — creating worktree + agent coding")

    # Create a worktree (non-agentic)
    wt_result = worker.trigger(
        function_id="worktree::create",
        payload={
            "repo": job["repo"],
            "branch": f"factory/{job_id}",
        },
    )
    job["worktree"] = wt_result
    job["history"].append({"event": "worktree created", "at": _now()})
    _set_job(job_id, job)

    # Start an agent turn to implement (agentic)
    worker.trigger(
        function_id="harness::send",
        payload={
            "session_id": f"factory_{job_id}_impl",
            "message": (
                f"Implement this issue: {job['issue']}\n"
                f"Plan: {job.get('plan', [])}\n"
                f"Work in the worktree. Use shell::fs::* and shell::exec."
            ),
            "options": {
                "functions": {"allow": ["shell::fs::*", "shell::exec"]},
                "max_turns": 20,
            },
        },
        action="void",
    )

    # Simulate completion → move to test
    job["status"] = "implemented"
    job["stage"] = "test"
    job["history"].append({"event": "implementation done", "at": _now()})
    _set_job(job_id, job)
    _publish("factory.test", job)
    return {"ok": True, "job_id": job_id, "stage": "implement"}


# ── stage: test ─────────────────────────────────────────────────────────────


def test(payload: dict) -> dict:
    data = payload.get("data", payload)
    job_id = data["job_id"]
    job = _get_job(job_id)
    job["status"] = "testing"
    job["stage"] = "test"
    _set_job(job_id, job)

    print(f"[factory:test] {job_id} — running tests")

    result = worker.trigger(
        function_id="shell::exec",
        payload={"command": "echo 'Running tests...' && exit 0", "timeout_ms": 15000},
    )

    if result.get("exit_code", 0) == 0:
        job["status"] = "tested"
        job["stage"] = "pr"
        job["history"].append({"event": "tests passed", "at": _now()})
        _set_job(job_id, job)
        _publish("factory.pr", job)
    else:
        job["status"] = "failed"
        job["stage"] = "test"
        job["history"].append({"event": "tests failed", "at": _now()})
        _set_job(job_id, job)

    return {"ok": True, "job_id": job_id, "stage": "test"}


# ── stage: PR ───────────────────────────────────────────────────────────────


def create_pr(payload: dict) -> dict:
    data = payload.get("data", payload)
    job_id = data["job_id"]
    job = _get_job(job_id)
    job["status"] = "opening_pr"
    job["stage"] = "pr"
    _set_job(job_id, job)

    print(f"[factory:pr] {job_id} — opening PR (gated by approval)")

    # In production: github::create_pr here.
    # For the demo, we simulate and route to approval.
    job["pr"] = {"number": 42, "title": job["issue"], "url": "https://github.com/.../pull/42"}
    job["status"] = "awaiting_approval"
    job["stage"] = "approve"
    job["history"].append({"event": "PR created, awaiting approval", "at": _now()})
    _set_job(job_id, job)

    # Request human approval for the merge
    worker.trigger(
        function_id="iii::durable::publish",
        payload={
            "queue": "factory.approve",
            "data": {
                "job_id": job_id,
                "action": "merge_pr",
                "pr": job["pr"],
                "message": f"Approve merge of PR #42: {job['issue']}",
            },
        },
        action="void",
    )

    return {"ok": True, "job_id": job_id, "stage": "pr"}


# ── stage: approve (human gate) ─────────────────────────────────────────────


def approve(payload: dict) -> dict:
    data = payload.get("data", payload)
    job_id = data["job_id"]
    job = _get_job(job_id)

    print(f"[factory:approve] {job_id} — processing approval")

    # In production, approval-gate handles this. For the demo, we simulate.
    job["status"] = "merged"
    job["stage"] = "done"
    job["history"].append({"event": "approved and merged", "at": _now()})
    _set_job(job_id, job)
    print(f"[factory] {job_id} — DONE!")

    return {"ok": True, "job_id": job_id, "stage": "done"}


# ── register ────────────────────────────────────────────────────────────────

worker.register_function("factory::submit", submit)
worker.register_function("factory::status", status)
worker.register_function("factory::plan", plan)
worker.register_function("factory::implement", implement)
worker.register_function("factory::test", test)
worker.register_function("factory::create_pr", create_pr)
worker.register_function("factory::approve", approve)

for topic, handler in [
    ("factory.plan", "factory::plan"),
    ("factory.implement", "factory::implement"),
    ("factory.test", "factory::test"),
    ("factory.pr", "factory::create_pr"),
    ("factory.approve", "factory::approve"),
]:
    worker.observe(
        {
            "function_id": "durable:subscriber",
            "args": {"queue": topic, "max_retries": 2, "backoff_ms": 1000},
        },
        handler,
    )


if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("factory worker: issue → plan → implement → test → PR → approve → merge")
    print("  iii call factory::submit --json '{\"repo\":\"my-app\",\"issue\":\"Add health check\"}'")
    threading.Event().wait()
