"""Agent with cross-session memory.

Try:
  # Tell the agent something to remember
  iii call assistant::chat --json '{"user":"alice","message":"I prefer dark mode and terse responses"}'

  # In a new session, the agent remembers
  iii call assistant::chat --json '{"user":"alice","message":"How should I format my reports?"}'
"""
import os, sys, threading, uuid
from iii import CallAction, InitOptions, register_worker

worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="assistant"))

def chat(payload: dict) -> dict:
    user = payload.get("user", "default")
    message = payload.get("message", "")
    session_id = payload.get("session_id") or f"user_{user}_{uuid.uuid4().hex[:8]}"
    print(f"[assistant] {user} (session {session_id}): {message}")
    worker.call({"function_id": "harness::send", "payload": {
        "session_id": session_id,
        "message": message,
        "options": {
            "functions": {"allow": ["memory::*"]},
            "max_turns": 10,
        },
    }, "action": CallAction.Void()})
    return {"ok": True, "session_id": session_id, "user": user}

def remember(payload: dict) -> dict:
    user = payload.get("user", "default")
    fact = payload.get("fact", "")
    bank = f"user_{user}"
    worker.call({"function_id": "memory::add", "payload": {
        "bank": bank, "content": fact, "pin": True,
    }, "action": CallAction.Void()})
    return {"ok": True, "bank": bank, "fact": fact}

def recall(payload: dict) -> dict:
    user = payload.get("user", "default")
    bank = f"user_{user}"
    result = worker.call({"function_id": "memory::recall", "payload": {"bank": bank, "query": payload.get("query", "")}})
    return result

worker.register_function("assistant::chat", chat)
worker.register_function("assistant::remember", remember)
worker.register_function("assistant::recall", recall)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("assistant worker: cross-session memory ready")
    threading.Event().wait()
