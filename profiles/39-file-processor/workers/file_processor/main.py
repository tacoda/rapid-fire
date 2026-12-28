"""File processing pipeline with directory watching."""
import os, sys, threading, time, json, shutil
from pathlib import Path
from iii import CallAction, InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="processor"))

WATCH_DIR = os.environ.get("WATCH_DIR", "./data/incoming")
DONE_DIR = os.environ.get("DONE_DIR", "./data/done")
ERROR_DIR = os.environ.get("ERROR_DIR", "./data/error")

def _state(fn, p): return worker.call({"function_id": fn, "payload": p})

def fs_changed(payload): return payload
worker.register_function("processor::fs_changed", fs_changed)

_last = {}

def watch_loop():
    for d in [WATCH_DIR, DONE_DIR, ERROR_DIR]:
        Path(d).mkdir(parents=True, exist_ok=True)
    while True:
        for fp in Path(WATCH_DIR).glob("*"):
            if fp.is_file():
                key = str(fp)
                mtime = fp.stat().st_mtime
                if key not in _last:
                    _last[key] = mtime
                    worker.call({"function_id": "processor::fs_changed", "payload": {"event": "created", "path": key}, "action": CallAction.Void()})
        time.sleep(1)

def on_file(payload):
    data = payload.get("input", payload)
    path = data.get("path", "")
    print(f"[processor] new file: {path}")
    worker.call({"function_id": "iii::durable::publish", "payload": {"topic": "files", "data": {"path": path}}, "action": CallAction.Void()})
    return {"ok": True}

def process_file(payload):
    data = payload.get("input", payload)
    path = data.get("path", "")
    fname = os.path.basename(path)
    try:
        content = Path(path).read_text()
        parsed = json.loads(content)
        _state("state::set", {"scope": "files", "key": fname, "value": {"status": "done", "data": parsed}})
        shutil.move(path, os.path.join(DONE_DIR, fname))
        print(f"[processor] done: {fname}")
    except Exception as e:
        _state("state::set", {"scope": "files", "key": fname, "value": {"status": "error", "error": str(e)}})
        shutil.move(path, os.path.join(ERROR_DIR, fname))
        print(f"[processor] error: {fname}: {e}")
    return {"ok": True}

worker.register_function("processor::on_file", on_file)
worker.register_function("processor::process", process_file)
_obs = worker.observe({"function_id": "processor::fs_changed"}, "processor::on_file")
_obs.ready(timeout=30)
_obs = worker.observe({"function_id": "queue::on-message", "args": {"topic": "files"}}, "processor::process")
_obs.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    t = threading.Thread(target=watch_loop, daemon=True)
    t.start()
    print(f"file-processor: watching {WATCH_DIR}")
    threading.Event().wait()
