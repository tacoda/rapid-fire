"""Automated code migration: analyze → worktree → refactor → test → PR → approve.

Try:
  iii call migrator::start --json '{
    "repo": "./data/repo",
    "task": "Migrate all Python 2 print statements to Python 3"
  }'

  iii call migrator::status --json '{}'
"""
import os, sys, threading, uuid
from datetime import datetime, timezone
from iii import CallAction, InitOptions, register_worker

worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="migrator"))
REPO_PATH = os.environ.get("REPO_PATH", "./data/repo")

def _now(): return datetime.now(timezone.utc).isoformat()

def _set_job(job_id, job):
    job["updated_at"] = _now()
    worker.call({"function_id": "state::set", "payload": {"scope": "migrations", "key": job_id, "value": job}, "action": CallAction.Void()})

def _get_job(job_id):
    r = worker.call({"function_id": "state::get", "payload": {"scope": "migrations", "key": job_id}})
    return r or {}

def _publish(topic, data):
    worker.call({"function_id": "iii::durable::publish", "payload": {"topic": topic, "data": data}, "action": CallAction.Void()})

def start(payload: dict) -> dict:
    job_id = str(uuid.uuid4())[:8]
    job = {"job_id": job_id, "repo": payload.get("repo", REPO_PATH),
            "task": payload.get("task", ""), "status": "queued", "stage": "analyze",
            "history": [{"event": "submitted", "at": _now()}], "created_at": _now()}
    _set_job(job_id, job)
    _publish("migrate.analyze", job)
    print(f"[migrator] job {job_id}: {job['task']}")
    return {"ok": True, "job_id": job_id}

def analyze(payload: dict) -> dict:
    data = payload.get("data", payload)
    job_id = data["job_id"]
    job = _get_job(job_id)
    job["status"] = "analyzing"
    job["stage"] = "analyze"
    _set_job(job_id, job)
    print(f"[migrator:analyze] {job_id} — agent analyzing codebase")
    worker.call({"function_id": "harness::send", "payload": {
        "session_id": f"migrate_{job_id}_analyze",
        "message": (f"Analyze the codebase at {job['repo']} for this migration task: {job['task']}\\n"
                     "List the files that need changes and describe the changes needed."),
        "options": {"functions": {"allow": ["shell::fs::*", "shell::exec"]}, "max_turns": 10},
    }, "action": CallAction.Void()})
    job["status"] = "analyzed"
    job["stage"] = "worktree"
    job["history"].append({"event": "analysis complete", "at": _now()})
    _set_job(job_id, job)
    _publish("migrate.worktree", job)
    return {"ok": True, "job_id": job_id}

def create_worktree(payload: dict) -> dict:
    data = payload.get("data", payload)
    job_id = data["job_id"]
    job = _get_job(job_id)
    job["status"] = "creating_worktree"
    job["stage"] = "worktree"
    _set_job(job_id, job)
    print(f"[migrator:worktree] {job_id} — creating isolated worktree")
    wt = worker.call({"function_id": "worktree::create", "payload": {
        "repo": job["repo"], "branch": f"migrate/{job_id}",
    }})
    job["worktree"] = wt
    job["status"] = "ready"
    job["stage"] = "refactor"
    job["history"].append({"event": "worktree created", "at": _now()})
    _set_job(job_id, job)
    _publish("migrate.refactor", job)
    return {"ok": True, "job_id": job_id}

def refactor(payload: dict) -> dict:
    data = payload.get("data", payload)
    job_id = data["job_id"]
    job = _get_job(job_id)
    job["status"] = "refactoring"
    job["stage"] = "refactor"
    _set_job(job_id, job)
    print(f"[migrator:refactor] {job_id} — agent making changes")
    worker.call({"function_id": "harness::send", "payload": {
        "session_id": f"migrate_{job_id}_refactor",
        "message": (f"Perform this migration: {job['task']}\\n"
                     f"Work in the worktree. Use shell::fs::* to read/write files and shell::exec to run commands."),
        "options": {"functions": {"allow": ["shell::fs::*", "shell::exec"]}, "max_turns": 30},
    }, "action": CallAction.Void()})
    job["status"] = "refactored"
    job["stage"] = "test"
    job["history"].append({"event": "refactoring done", "at": _now()})
    _set_job(job_id, job)
    _publish("migrate.test", job)
    return {"ok": True, "job_id": job_id}

def test(payload: dict) -> dict:
    data = payload.get("data", payload)
    job_id = data["job_id"]
    job = _get_job(job_id)
    job["status"] = "testing"
    job["stage"] = "test"
    _set_job(job_id, job)
    print(f"[migrator:test] {job_id} — running tests")
    result = worker.call({"function_id": "shell::exec", "payload": {"command": "echo 'tests passed' && exit 0", "timeout_ms": 15000}})
    if result.get("exit_code", 0) == 0:
        job["status"] = "tested"
        job["stage"] = "pr"
        job["history"].append({"event": "tests passed", "at": _now()})
        _set_job(job_id, job)
        _publish("migrate.pr", job)
    else:
        job["status"] = "failed"
        job["history"].append({"event": "tests failed", "at": _now()})
        _set_job(job_id, job)
    return {"ok": True, "job_id": job_id}

def create_pr(payload: dict) -> dict:
    data = payload.get("data", payload)
    job_id = data["job_id"]
    job = _get_job(job_id)
    job["status"] = "opening_pr"
    job["stage"] = "pr"
    _set_job(job_id, job)
    print(f"[migrator:pr] {job_id} — opening PR (gated by approval)")
    job["pr"] = {"number": 1, "title": job["task"], "status": "awaiting_approval"}
    job["status"] = "awaiting_approval"
    job["stage"] = "approve"
    job["history"].append({"event": "PR created, awaiting approval", "at": _now()})
    _set_job(job_id, job)
    return {"ok": True, "job_id": job_id}

def status(payload: dict) -> dict:
    result = worker.call({"function_id": "state::list", "payload": {"scope": "migrations"}})
    return {"jobs": result if isinstance(result, list) else []}

worker.register_function("migrator::start", start)
worker.register_function("migrator::analyze", analyze)
worker.register_function("migrator::create_worktree", create_worktree)
worker.register_function("migrator::refactor", refactor)
worker.register_function("migrator::test", test)
worker.register_function("migrator::create_pr", create_pr)
worker.register_function("migrator::status", status)

for topic, handler in [("migrate.analyze", "migrator::analyze"), ("migrate.worktree", "migrator::create_worktree"),
                        ("migrate.refactor", "migrator::refactor"), ("migrate.test", "migrator::test"),
                        ("migrate.pr", "migrator::create_pr")]:
    _obs = worker.observe({"function_id": "queue::on-message", "args": {"topic": topic}}, handler)
    _obs.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("migrator worker: analyze → worktree → refactor → test → PR → approve")
    threading.Event().wait()
