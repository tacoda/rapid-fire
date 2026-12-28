"""Sandboxed coding agent: writes and runs code in a microVM.

Try:
  iii call coder::run --json '{
    "task": "Write a Python function that computes fibonacci numbers and test it"
  }'

The agent writes code and executes it via shell::exec with
target: { kind: "sandbox" } — the code runs in an ephemeral microVM,
not on your host machine.
"""
import os, sys, threading, uuid
from iii import CallAction, InitOptions, register_worker

worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="coder"))

def run_task(payload: dict) -> dict:
    task = payload.get("task", "")
    session_id = f"coder_{uuid.uuid4().hex[:8]}"
    print(f"[coder] task: {task}")
    worker.call({"function_id": "harness::send", "payload": {
        "session_id": session_id,
        "message": (
            f"{task}\\n\\n"
            "Write the code, then execute it using shell::exec with "
            "target: { kind: 'sandbox' } to run it safely in a microVM. "
            "Report the output."
        ),
        "options": {
            "functions": {"allow": ["shell::exec", "shell::fs::*"]},
            "max_turns": 15,
        },
    }, "action": CallAction.Void()})
    return {"ok": True, "session_id": session_id}

worker.register_function("coder::run", run_task)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("coder worker: sandboxed code execution ready")
    threading.Event().wait()
