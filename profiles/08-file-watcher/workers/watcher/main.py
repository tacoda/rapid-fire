"""File watcher using function-based events (iii 0.26+ observers).

Instead of a custom trigger type, the watcher registers a regular function
'fs::changed' and calls it when a file changes. Other workers observe it:

    _obs = worker.observe({"function_id": "fs::changed"}, "my_handler")
    _obs.ready(timeout=30)

This is the 0.26+ pattern: event sources are functions, not trigger types.
Any worker can publish events by calling a function; any worker can react
by observing that function.

Try:
  mkdir -p data/watched
  echo "hello" > data/watched/test.txt
  iii call state::list --json '{"scope":"fs-events"}'
"""

import os
import sys
import threading
import time
from pathlib import Path

from iii import CallAction, InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="watcher"),
)

WATCH_DIR = os.environ.get("WATCH_DIR", "./data/watched")

# ── the event function: others observe this ──────────────────────────────

def fs_changed(payload: dict) -> dict:
    """Published when a file changes. Observe this function to react."""
    return payload  # echo back; observers receive this as input

worker.register_function("fs::changed", fs_changed,
    description="Fires when a file under WATCH_DIR changes. Observe it.")

# ── a handler that observes fs::changed ──────────────────────────────────

def on_file_change(payload: dict) -> dict:
    """Observer handler: receives the fs::changed payload as input."""
    # The observer envelope wraps the data; extract input
    data = payload.get("input", payload)
    event = data.get("event", "unknown")
    path = data.get("path", "unknown")
    print(f"[handler] file {event}: {path}")
    worker.call({"function_id": "state::set", "payload": {
            "scope": "fs-events",
            "key": path.replace("/", "_"),
            "value": {"event": event, "path": path, "at": time.time()},
        }, "action": CallAction.Void()})
    return {"ok": True}

worker.register_function("watcher::on-change", on_file_change)

# Observe our own event function
_obs = worker.observe({"function_id": "fs::changed"}, "watcher::on-change")
_obs.ready(timeout=30)

# ── the file watching loop ───────────────────────────────────────────────

_last_mtimes: dict[str, float] = {}

def watch_loop():
    Path(WATCH_DIR).mkdir(parents=True, exist_ok=True)
    print(f"[watcher] watching {WATCH_DIR}")
    while True:
        try:
            for filepath in Path(WATCH_DIR).rglob("*"):
                if not filepath.is_file():
                    continue
                key = str(filepath)
                mtime = filepath.stat().st_mtime
                if key not in _last_mtimes:
                    _last_mtimes[key] = mtime
                    _fire("created", key)
                elif _last_mtimes[key] != mtime:
                    _last_mtimes[key] = mtime
                    _fire("modified", key)
        except Exception as e:
            print(f"[watcher] error: {e}")
        time.sleep(1)

def _fire(event_type: str, path: str):
    """Call the fs::changed function to notify all observers."""
    print(f"[watcher] firing: {event_type} {path}")
    worker.call({"function_id": "fs::changed", "payload": {"event": event_type, "path": path}, "action": CallAction.Void()})

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    t = threading.Thread(target=watch_loop, daemon=True)
    t.start()
    print("watcher worker: fs::changed function published (observe it!)")
    threading.Event().wait()
