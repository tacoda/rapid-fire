"""Full-stack app: every iii primitive on one bus.

Demonstrates how all the pieces compose:
  - HTTP endpoints (sync)
  - Queue processing (async)
  - State persistence (KV store)
  - Stream events (append-only log)
  - Cron scheduling (periodic tasks)
  - Harness (agentic turns)
  - Shell (system access)
  - FP (data pipelines)
  - State triggers (reactive side effects)

Try:
  # HTTP: create a task
  curl -X POST http://127.0.0.1:3111/tasks \\
    -H 'Content-Type: application/json' \\
    -d '{"title":"Build something cool","priority":"high"}'

  # Queue: process it async
  iii call iii::durable::publish --json '{"queue":"tasks","data":{"action":"process"}}'

  # Agent: ask about your tasks
  iii call harness::send --json '{
    "session_id": "fullstack",
    "message": "What tasks do I have? Use app::list_tasks.",
    "options": {"functions": {"allow": ["app::list_tasks"]}}
  }'

  # Dashboard: see everything
  curl http://127.0.0.1:3111/dashboard
"""

import os
import sys
import threading
import uuid
from datetime import datetime, timezone

from iii import CallAction, InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="app"),
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _state(fn: str, payload: dict) -> dict:
    return worker.call({"function_id": fn, "payload": payload})


def _publish(topic: str, data: dict):
    worker.call({"function_id": "iii::durable::publish", "payload": {"topic": topic, "data": data}, "action": CallAction.Void()})


def _stream(item: dict):
    worker.call({"function_id": "stream::append", "payload": {"stream": "app-events", "item": {**item, "at": _now()}}, "action": CallAction.Void()})


# ── HTTP handlers ───────────────────────────────────────────────────────────


def create_task(payload: dict) -> dict:
    body = payload.get("body", {})
    task_id = str(uuid.uuid4())[:8]
    task = {
        "id": task_id,
        "title": body.get("title", "Untitled"),
        "priority": body.get("priority", "normal"),
        "status": "pending",
        "created_at": _now(),
    }
    _state("state::set", {"scope": "tasks", "key": task_id, "value": task})
    _stream({"event": "task.created", "task_id": task_id, "title": task["title"]})
    _publish("tasks", {"action": "process", "task_id": task_id})
    return {"status_code": 201, "body": task}


def list_tasks(payload: dict) -> dict:
    """Agent-callable: list all tasks."""
    result = _state("state::list", {"scope": "tasks"})
    tasks = result if isinstance(result, list) else []
    return {"tasks": tasks, "count": len(tasks)}


def get_dashboard(payload: dict) -> dict:
    tasks = _state("state::list", {"scope": "tasks"})
    events = worker.call({"function_id": "stream::list", "payload": {"stream": "app-events"}})
    return {
        "status_code": 200,
        "body": {
            "tasks": tasks if isinstance(tasks, list) else [],
            "recent_events": events.get("items", [])[-10:],
            "timestamp": _now(),
        },
    }


def health(payload: dict) -> dict:
    return {"status_code": 200, "body": {"status": "ok", "workers": "all systems nominal"}}


# ── Queue consumer ──────────────────────────────────────────────────────────


def process_task(payload: dict) -> dict:
    data = payload.get("data", payload)
    task_id = data.get("task_id")
    if not task_id:
        return {"ok": False, "reason": "no task_id"}

    print(f"[app:queue] processing task {task_id}")

    # Update task status
    result = _state("state::get", {"scope": "tasks", "key": task_id})
    task = result
    if task:
        task["status"] = "processing"
        task["processed_at"] = _now()
        _state("state::set", {"scope": "tasks", "key": task_id, "value": task})
        _stream({"event": "task.processing", "task_id": task_id})

    return {"ok": True, "task_id": task_id}


# ── State trigger: react to task changes ────────────────────────────────────


def on_task_change(payload: dict) -> dict:
    event_type = payload.get("event_type", "")
    key = payload.get("key", "")
    print(f"[app:reactive] task {key} {event_type}")
    _stream({"event": f"task.{event_type}", "task_id": key})
    return {"ok": True}


# ── Cron: periodic summary ──────────────────────────────────────────────────


def hourly_summary(payload: dict) -> dict:
    result = _state("state::list", {"scope": "tasks"})
    count = len(result if isinstance(result, list) else [])
    print(f"[app:cron] hourly summary: {count} tasks")
    _stream({"event": "summary.hourly", "task_count": count})
    return {"ok": True, "count": count}


# ── register everything ─────────────────────────────────────────────────────

worker.register_function("app::create_task", create_task)
worker.register_function("app::list_tasks", list_tasks)
worker.register_function("app::dashboard", get_dashboard)
worker.register_function("app::health", health)
worker.register_function("app::process_task", process_task)
worker.register_function("app::on_task_change", on_task_change)
worker.register_function("app::hourly_summary", hourly_summary)

# HTTP routes
_obs = worker.observe(
    {"function_id": "http::on-request", "args": {"path": "/health", "method": "GET"}},
    "app::health",
)
_obs.ready(timeout=30)
_obs = worker.observe(
    {"function_id": "http::on-request", "args": {"path": "/tasks", "method": "POST"}},
    "app::create_task",
)
_obs.ready(timeout=30)
_obs = worker.observe(
    {"function_id": "http::on-request", "args": {"path": "/tasks", "method": "GET"}},
    "app::list_tasks",
)
_obs.ready(timeout=30)
_obs = worker.observe(
    {"function_id": "http::on-request", "args": {"path": "/dashboard", "method": "GET"}},
    "app::dashboard",
)
_obs.ready(timeout=30)

# Queue consumer
_obs = worker.observe(
    {"function_id": "queue::on-message", "args": {"topic": "tasks"}},
    "app::process_task",
)
_obs.ready(timeout=30)

# State trigger: react to task changes
_obs = worker.observe(
    {"function_id": "state::on-changed", "args": {"scope": "tasks"}},
    "app::on_task_change",
)
_obs.ready(timeout=30)

# Cron: hourly summary
_obs = worker.observe(
    {"function_id": "cron::on-tick", "args": {"expression": "0 0 * * * *"}},
    "app::hourly_summary",
)
_obs.ready(timeout=30)


if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("full-stack app: HTTP + queue + state + stream + cron + harness + shell + fp")
    print("  http://127.0.0.1:3111/health")
    print("  http://127.0.0.1:3111/tasks")
    print("  http://127.0.0.1:3111/dashboard")
    threading.Event().wait()
