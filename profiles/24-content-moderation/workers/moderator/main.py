"""AI content moderation pipeline.

Try:
  curl -X POST http://127.0.0.1:3111/moderate \\
    -H 'Content-Type: application/json' \\
    -d '{"content":"This is a perfectly nice comment!","user":"alice"}'

  curl -X POST http://127.0.0.1:3111/moderate \\
    -H 'Content-Type: application/json' \\
    -d '{"content":"You are terrible and I hope bad things happen to you","user":"bob"}'

  # Check the moderation queue:
  iii call moderator::queue --json '{}'
"""
import os, sys, threading, uuid
from datetime import datetime, timezone
from iii import CallAction, InitOptions, register_worker

worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="moderator"))

def _now(): return datetime.now(timezone.utc).isoformat()

def submit(payload: dict) -> dict:
    body = payload.get("body", {})
    content_id = str(uuid.uuid4())[:8]
    item = {"content_id": content_id, "content": body.get("content", ""),
             "user": body.get("user", "anonymous"), "status": "pending", "submitted_at": _now()}
    worker.call({"function_id": "state::set", "payload": {"scope": "moderation", "key": content_id, "value": item}, "action": CallAction.Void()})
    worker.call({"function_id": "iii::durable::publish", "payload": {"topic": "moderation", "data": item}, "action": CallAction.Void()})
    return {"status_code": 202, "body": {"content_id": content_id, "status": "pending_review"}}

def moderate(payload: dict) -> dict:
    item = payload.get("data", payload)
    content_id = item.get("content_id")
    content = item.get("content", "")
    print(f"[moderator] reviewing {content_id}: {content[:80]}...")
    worker.call({"function_id": "harness::send", "payload": {
        "session_id": f"mod_{content_id}",
        "message": (
            f"Moderate this user content: \"{content}\"\\n\\n"
            "Classify as: safe, flagged, or harmful. "
            "Call moderator::decision with content_id="
            f"'{content_id}', decision ('approve'|'escalate'|'reject'), and reason."
        ),
        "options": {"functions": {"allow": ["moderator::decision"]}, "max_turns": 5},
    }, "action": CallAction.Void()})
    return {"ok": True, "content_id": content_id}

def decision(payload: dict) -> dict:
    content_id = payload.get("content_id")
    decision_val = payload.get("decision")
    reason = payload.get("reason", "")
    print(f"[moderator] decision for {content_id}: {decision_val} ({reason})")
    result = worker.call({"function_id": "state::get", "payload": {"scope": "moderation", "key": content_id}})
    item = result or {}
    item["decision"] = decision_val
    item["reason"] = reason
    item["decided_at"] = _now()
    if decision_val == "approve":
        item["status"] = "approved"
    elif decision_val == "reject":
        item["status"] = "rejected"
    else:
        item["status"] = "escalated"
    worker.call({"function_id": "state::set", "payload": {"scope": "moderation", "key": content_id, "value": item}, "action": CallAction.Void()})
    return {"ok": True, "content_id": content_id, "status": item["status"]}

def queue(payload: dict) -> dict:
    result = worker.call({"function_id": "state::list", "payload": {"scope": "moderation"}})
    items = result if isinstance(result, list) else []
    if isinstance(items, dict):
        items = list(items.values())
    return {"items": items, "pending": len([i for i in items if i.get("status") == "pending"])}

worker.register_function("moderator::submit", submit)
worker.register_function("moderator::moderate", moderate)
worker.register_function("moderator::decision", decision)
worker.register_function("moderator::queue", queue)
_obs = worker.observe({"function_id": "http::on-request", "args": {"path": "/moderate", "method": "POST"}}, "moderator::submit")
_obs.ready(timeout=30)
_obs = worker.observe({"function_id": "queue::on-message", "args": {"topic": "moderation"}}, "moderator::moderate")
_obs.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("moderator worker: POST /moderate → agent classification → auto-approve/escalate")
    threading.Event().wait()
