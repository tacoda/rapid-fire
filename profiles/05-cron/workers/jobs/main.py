"""Scheduled jobs bound to cron expressions.

Demonstrates: cron::on-tick observer type + state worker for tracking run counts.

Schedules (seconds field first!):
  */5 * * * * *   → every 5 seconds: heartbeat
  0 * * * * *     → every minute:    stats report
  0 */2 * * * *   → every 2 minutes: cleanup

Watch the state worker to see run counts increment:
  iii call state::get --json '{"scope":"cron","key":"heartbeat_count"}'
"""

import os
import sys
import threading
from datetime import datetime, timezone

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="jobs"),
)


def _state(function_id: str, payload: dict) -> dict:
    return worker.call({"function_id": function_id, "payload": payload})


def _increment(key: str) -> int:
    result = _state("state::get", {"scope": "cron", "key": key})
    count = (result or 0) + 1
    _state("state::set", {"scope": "cron", "key": key, "value": count})
    return count


def heartbeat(payload: dict) -> dict:
    count = _increment("heartbeat_count")
    now = datetime.now(timezone.utc).isoformat()
    print(f"[heartbeat] tick #{count} at {now}")
    return {"tick": count, "at": now}


def stats_report(payload: dict) -> dict:
    count = _increment("report_count")
    hb = _state("state::get", {"scope": "cron", "key": "heartbeat_count"})
    print(f"[report] #{count} — heartbeats so far: {hb or 0}")
    return {"report": count, "heartbeats": hb or 0}


def cleanup(payload: dict) -> dict:
    count = _increment("cleanup_count")
    print(f"[cleanup] run #{count} — pretending to delete old rows")
    return {"cleanup": count}


worker.register_function("jobs::heartbeat", heartbeat)
worker.register_function("jobs::stats_report", stats_report)
worker.register_function("jobs::cleanup", cleanup)

# Bind cron::on-tick observers. Format: second minute hour day-of-month month day-of-week
_obs = worker.observe(
    {"function_id": "cron::on-tick", "args": {"expression": "*/5 * * * * *"}},
    "jobs::heartbeat",
)
_obs.ready(timeout=30)
_obs = worker.observe(
    {"function_id": "cron::on-tick", "args": {"expression": "0 * * * * *"}},
    "jobs::stats_report",
)
_obs.ready(timeout=30)
_obs = worker.observe(
    {"function_id": "cron::on-tick", "args": {"expression": "0 */2 * * * *"}},
    "jobs::cleanup",
)
_obs.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("jobs worker: 3 cron schedules bound")
    print("  heartbeat    every 5s")
    print("  stats_report every 1m")
    print("  cleanup      every 2m")
    threading.Event().wait()
