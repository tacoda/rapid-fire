"""A queue consumer that processes 'tasks' topic messages.

Demonstrates: durable:subscriber trigger + iii::durable::publish.
Messages are retried on failure (up to max_retries) and land in a DLQ
when retries are exhausted.

Try:
  # Publish a task
  iii call iii::durable::publish --json '{"queue":"tasks","data":{"kind":"resize","image":"cat.png"}}'

  # Publish a task that fails (unknown kind) to see retries + DLQ
  iii call iii::durable::publish --json '{"queue":"tasks","data":{"kind":"explode"}}'

  # Check DLQ
  iii call engine::queue::dlq_messages --json '{"queue":"tasks"}'
"""

import os
import sys
import threading
import time

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="processor"),
)


def process_task(payload: dict) -> dict:
    """Consume one message from the 'tasks' queue."""
    data = payload.get("data", payload)
    kind = data.get("kind", "unknown")

    print(f"[processor] handling task: kind={kind} data={data}")

    if kind == "explode":
        # Simulate a transient failure — the queue will retry this.
        raise ValueError("simulated failure — watch it retry")

    if kind == "resize":
        time.sleep(0.5)  # simulate work
        return {"ok": True, "result": f"resized {data.get('image')}"}

    if kind == "email":
        time.sleep(0.3)
        return {"ok": True, "result": f"sent email to {data.get('to')}"}

    return {"ok": True, "result": f"processed unknown kind: {kind}"}


worker.register_function("processor::handle", process_task)

# Bind a durable subscriber: consume from 'tasks' with retries + DLQ.
worker.observe(
    {
        "function_id": "durable:subscriber",
        "args": {
            "queue": "tasks",
            "max_retries": 3,
            "backoff_ms": 500,
        },
    },
    "processor::handle",
)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("processor worker: consuming from 'tasks' queue (max_retries=3)")
    threading.Event().wait()
