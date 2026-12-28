"""App worker that emits structured log events to a 'logs' topic.

Demonstrates: publishing structured log events via iii::durable::publish.
The collector worker consumes these and aggregates them in state.

Try:
  iii call app::do_work --json '{"task":"process_order","level":"info"}'
  iii call app::do_work --json '{"task":"process_order","level":"error"}'
"""

import os
import sys
import threading
import time
import uuid
from datetime import datetime, timezone

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="app"),
)

TOPIC = "logs"


def _publish_log(level: str, message: str, **fields) -> None:
    event = {
        "id": str(uuid.uuid4())[:8],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "level": level,
        "source": "app",
        "message": message,
        **fields,
    }
    worker.call({
        "function_id": "iii::durable::publish",
        "payload": {"topic": TOPIC, "data": event},
    })


def do_work(payload: dict) -> dict:
    task = payload.get("task", "unknown")
    level = payload.get("level", "info")

    _publish_log("info", f"starting task: {task}", task=task)
    time.sleep(0.1)

    if level == "error":
        _publish_log("error", f"task failed: {task}", task=task, error="simulated failure")
        return {"ok": False, "task": task, "error": "simulated"}

    _publish_log(level, f"task progress: {task}", task=task, progress=50)
    time.sleep(0.1)
    _publish_log("info", f"task completed: {task}", task=task, duration_ms=200)
    return {"ok": True, "task": task}


worker.register_function("app::do_work", do_work)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print(f"app worker: publishing logs to '{TOPIC}' topic")
    threading.Event().wait()
