"""Custom fs::watch trigger type + a reactive handler.

Demonstrates: registerTriggerType — turning a native event source
(filesystem changes) into a first-class iii trigger that any worker
can bind to.

The watcher:
  1. Publishes a new trigger type 'fs::watch'
  2. Watches a directory for file changes (using watchdog)
  3. When a file changes, fires all bound functions

The handler:
  - Binds to 'fs::watch' and logs each change to the state worker

Try:
  mkdir -p data/watched
  echo "hello" > data/watched/test.txt
  # Watch the state worker for the logged event:
  iii call state::list --json '{"scope":"fs-events"}'
"""

import os
import sys
import threading
import time
from pathlib import Path

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="watcher"),
)

WATCH_DIR = os.environ.get("WATCH_DIR", "./data/watched")

# In-memory registry of trigger bindings: trigger_id → {function_id, config}
bindings: dict[str, dict] = {}


# ── custom trigger type: fs::watch ──────────────────────────────────────────


def register_fs_trigger(params: dict) -> dict:
    trigger_id = params["id"]
    bindings[trigger_id] = {
        "function_id": params["function_id"],
        "config": params.get("config", {}),
    }
    print(f"[fs::watch] bound {trigger_id} → {params['function_id']}")
    return {"ok": True}


def unregister_fs_trigger(params: dict) -> dict:
    trigger_id = params["id"]
    bindings.pop(trigger_id, None)
    print(f"[fs::watch] unbound {trigger_id}")
    return {"ok": True}


worker.register_trigger_type(
    {"id": "fs::watch", "description": "Fires when a file under `path` changes."},
    {
        "registerTrigger": register_fs_trigger,
        "unregisterTrigger": unregister_fs_trigger,
    },
)


# ── the file watching loop ──────────────────────────────────────────────────

# Simple polling-based watcher (watchdog would be better but adds a dep).
# In production you'd use watchdog/notify/fsevents here.
_last_mtimes: dict[str, float] = {}


def watch_loop():
    Path(WATCH_DIR).mkdir(parents=True, exist_ok=True)
    print(f"[fs::watch] watching {WATCH_DIR}")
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
            print(f"[fs::watch] error: {e}")
        time.sleep(1)


def _fire(event_type: str, path: str):
    for trigger_id, binding in bindings.items():
        config = binding["config"]
        # Check if this binding cares about this path
        watch_path = config.get("path", WATCH_DIR)
        if not path.startswith(watch_path):
            continue
        print(f"[fs::watch] firing {trigger_id}: {event_type} {path}")
        worker.trigger(
            function_id=binding["function_id"],
            payload={"event": event_type, "path": path},
            action="void",
        )


# ── a handler that binds to fs::watch ───────────────────────────────────────


def on_file_change(payload: dict) -> dict:
    event = payload.get("event")
    path = payload.get("path")
    print(f"[handler] file {event}: {path}")
    # Log to state worker
    worker.trigger(
        function_id="state::set",
        payload={
            "scope": "fs-events",
            "key": path.replace("/", "_"),
            "value": {"event": event, "path": path, "at": time.time()},
        },
        action="void",
    )
    return {"ok": True}


worker.register_function("watcher::on-change", on_file_change)

# Bind our own handler to our own trigger type
worker.observe(
    {
        "function_id": "fs::watch",
        "args": {"path": WATCH_DIR},
    },
    "watcher::on-change",
)


if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    # Start the watch loop in a daemon thread
    t = threading.Thread(target=watch_loop, daemon=True)
    t.start()
    print("watcher worker: fs::watch trigger type published")
    threading.Event().wait()
