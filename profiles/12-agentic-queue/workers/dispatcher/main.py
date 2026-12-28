"""Agentic queue dispatcher.

Work arrives on the 'tasks' queue. The dispatcher starts a harness turn
for each task. The agent can use shell::exec (gated by approval-gate for
sensitive commands).

Demonstrates: queue → harness::send → agent loop → approval-gate → shell.

Try:
  iii call iii::durable::publish --json '{
    "queue": "tasks",
    "data": {
      "instruction": "List the files in the current directory using shell::fs::ls"
    }
  }'

  # Check pending approvals:
  iii call approval::list-pending --json '{}'
"""

import os
import sys
import threading
import uuid

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="dispatcher"),
)


def dispatch_task(payload: dict) -> dict:
    """Consume a task from the queue and start an agent turn."""
    data = payload.get("data", payload)
    instruction = data.get("instruction", "Say hello")
    task_id = data.get("task_id", str(uuid.uuid4())[:8])
    session_id = f"task_{task_id}"

    print(f"[dispatcher] task {task_id}: starting agent turn")
    print(f"[dispatcher] instruction: {instruction}")

    # Start a harness turn. Allow the agent to use shell functions.
    # Sensitive commands will be held by approval-gate.
    result = worker.trigger(
        function_id="harness::send",
        payload={
            "session_id": session_id,
            "message": instruction,
            "options": {
                "functions": {
                    "allow": ["shell::fs::*", "shell::exec", "state::*"],
                },
                "max_turns": 10,
            },
        },
    )

    print(f"[dispatcher] turn started: {result}")
    return {"ok": True, "task_id": task_id, "session_id": session_id}


worker.register_function("dispatcher::handle", dispatch_task)

worker.observe(
    {
        "function_id": "durable:subscriber",
        "args": {"queue": "tasks", "max_retries": 2, "backoff_ms": 1000},
    },
    "dispatcher::handle",
)


if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("dispatcher worker: consuming 'tasks' queue → harness::send")
    threading.Event().wait()
