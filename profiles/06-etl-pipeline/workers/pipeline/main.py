"""ETL pipeline: fetch a page, extract data, store it — all via fp::pipe.

Demonstrates: composing existing workers into a pipeline without writing
plumbing code. The pipeline worker just defines the pipe and schedules it.

The pipe:
  1. scrapling::fetch       — fetch a URL
  2. fp::get {path}"        — extract a field from the result
  3. fp::take {n: 500}      — truncate to first 500 chars
  4. state::set             — persist the result

Run manually:
  iii call pipeline::run --json '{"url":"https://example.com"}'

Or wait for the cron schedule (every 30s) to fetch hn.algolia.com.
"""

import os
import sys
import threading

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="pipeline"),
)


def run_pipeline(payload: dict) -> dict:
    url = payload.get("url", "https://example.com")
    key = payload.get("key", "last_fetch")

    result = worker.call({"function_id": "fp::pipe", "payload": {
            "steps": [
                {
                    "function_id": "scrapling::fetch",
                    "payload": {"url": url},
                },
                {
                    "function_id": "fp::get",
                    "payload": {"path": "/content"},
                },
                {
                    "function_id": "fp::take",
                    "payload": {"n": 500},
                },
                {
                    "function_id": "state::set",
                    "payload": {"scope": "etl", "key": key},
                    "into": "/value",
                },
            ],
        }})
    return {"url": url, "key": key, "pipe_result": result}


def scheduled_fetch(payload: dict) -> dict:
    """Cron-triggered fetch of Hacker News top stories."""
    return run_pipeline({
        "url": "https://hn.algolia.com/api/v1/front_page",
        "key": "hn_front_page",
    })


worker.register_function("pipeline::run", run_pipeline)
worker.register_function("pipeline::scheduled", scheduled_fetch)

# Fetch HN front page every 30 seconds
_obs = worker.observe(
    {"function_id": "cron::on-tick", "args": {"expression": "*/30 * * * * *"}},
    "pipeline::scheduled",
)
_obs.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("pipeline worker: ETL pipe defined, cron every 30s")
    print("  manual: iii call pipeline::run --json '{\"url\":\"https://example.com\"}'")
    threading.Event().wait()
