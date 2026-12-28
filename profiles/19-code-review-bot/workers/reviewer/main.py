"""Automated PR review bot.

HTTP webhook receives GitHub PR events → queue → agent reviews diff →
posts comments. Approval-gate guards sensitive actions.

Try:
  curl -X POST http://127.0.0.1:3111/webhooks/pull_request \\
    -H 'Content-Type: application/json' \\
    -d '{"action":"opened","pull_request":{"number":42,"title":"Add feature","body":"..."}}'
"""
import os, sys, threading, uuid
from datetime import datetime, timezone
from iii import CallAction, InitOptions, register_worker

worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="reviewer"))

def _now(): return datetime.now(timezone.utc).isoformat()

def receive_webhook(payload: dict) -> dict:
    body = payload.get("body", {})
    action = body.get("action")
    pr = body.get("pull_request", {})
    if action not in ("opened", "synchronize"):
        return {"status_code": 200, "body": {"ignored": action}}
    event = {"event_id": str(uuid.uuid4())[:8], "action": action, "pr": pr, "received_at": _now()}
    worker.call({"function_id": "iii::durable::publish", "payload": {"topic": "pr_reviews", "data": event}, "action": CallAction.Void()})
    return {"status_code": 202, "body": {"accepted": True, "event_id": event["event_id"]}}

def review_pr(payload: dict) -> dict:
    event = payload.get("data", payload)
    pr = event.get("pr", {})
    pr_number = pr.get("number")
    print(f"[reviewer] reviewing PR #{pr_number}: {pr.get('title')}")
    worker.call({"function_id": "harness::send", "payload": {
        "session_id": f"review_{pr_number}",
        "message": f"Review PR #{pr_number}: {pr.get('title')}\\n{pr.get('body', '')}\\nProvide concise review comments.",
        "options": {"functions": {"allow": ["github::*", "shell::fs::*"]}, "max_turns": 15},
    }, "action": CallAction.Void()})
    return {"ok": True, "pr": pr_number}

worker.register_function("reviewer::webhook", receive_webhook)
worker.register_function("reviewer::review", review_pr)
_obs = worker.observe({"function_id": "http::on-request", "args": {"path": "/webhooks/pull_request", "method": "POST"}}, "reviewer::webhook")
_obs.ready(timeout=30)
_obs = worker.observe({"function_id": "queue::on-message", "args": {"topic": "pr_reviews"}}, "reviewer::review")
_obs.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("reviewer worker: POST /webhooks/pull_request → agent review")
    threading.Event().wait()
