"""Agentic web research: plan searches, fetch pages, synthesize findings.

Try:
  iii call researcher::investigate --json '{
    "question": "What are the key features of the iii process communication engine?"
  }'

The agent will plan searches, fetch pages using scrapling::fetch,
extract content with fp::get, and synthesize a report.
"""
import os, sys, threading, uuid
from datetime import datetime, timezone
from iii import CallAction, InitOptions, register_worker

worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="researcher"))

def _now(): return datetime.now(timezone.utc).isoformat()

def investigate(payload: dict) -> dict:
    question = payload.get("question", "")
    research_id = str(uuid.uuid4())[:8]
    print(f"[researcher] investigating: {question}")
    worker.call({"function_id": "state::set", "payload": {
        "scope": "research", "key": research_id,
        "value": {"research_id": research_id, "question": question,
                   "status": "in_progress", "sources": [], "findings": "",
                   "started_at": _now()},
    }, "action": CallAction.Void()})
    worker.call({"function_id": "harness::send", "payload": {
        "session_id": f"research_{research_id}",
        "message": (
            f"Research this question: {question}\\n\\n"
            "Plan your approach:\\n"
            "1. Use scrapling::fetch to fetch relevant web pages\\n"
            "2. Use fp::get to extract key content from results\\n"
            "3. Use researcher::add_source to record each source\\n"
            "4. Use researcher::submit_findings to submit your final report\\n\\n"
            f"research_id: {research_id}"
        ),
        "options": {
            "functions": {"allow": ["scrapling::fetch", "fp::*", "researcher::add_source", "researcher::submit_findings"]},
            "max_turns": 20,
        },
    }, "action": CallAction.Void()})
    return {"ok": True, "research_id": research_id, "status": "in_progress"}

def add_source(payload: dict) -> dict:
    research_id = payload.get("research_id")
    url = payload.get("url")
    title = payload.get("title", "")
    snippet = payload.get("snippet", "")
    result = worker.call({"function_id": "state::get", "payload": {"scope": "research", "key": research_id}})
    r = result.get("value") or {}
    r.setdefault("sources", []).append({"url": url, "title": title, "snippet": snippet, "at": _now()})
    worker.call({"function_id": "state::set", "payload": {"scope": "research", "key": research_id, "value": r}, "action": CallAction.Void()})
    return {"ok": True, "sources_count": len(r["sources"])}

def submit_findings(payload: dict) -> dict:
    research_id = payload.get("research_id")
    findings = payload.get("findings", "")
    result = worker.call({"function_id": "state::get", "payload": {"scope": "research", "key": research_id}})
    r = result.get("value") or {}
    r["findings"] = findings
    r["status"] = "complete"
    r["completed_at"] = _now()
    worker.call({"function_id": "state::set", "payload": {"scope": "research", "key": research_id, "value": r}, "action": CallAction.Void()})
    print(f"[researcher] research {research_id} COMPLETE")
    return {"ok": True, "research_id": research_id, "status": "complete"}

def results(payload: dict) -> dict:
    research_id = payload.get("research_id")
    result = worker.call({"function_id": "state::get", "payload": {"scope": "research", "key": research_id}})
    return result.get("value") or {"error": "not found"}

worker.register_function("researcher::investigate", investigate)
worker.register_function("researcher::add_source", add_source)
worker.register_function("researcher::submit_findings", submit_findings)
worker.register_function("researcher::results", results)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("researcher worker: agentic web research ready")
    threading.Event().wait()
