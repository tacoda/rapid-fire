"""Incident response: cron detects → agent investigates → human approves fix.

Try:
  # Simulate an alert
  iii call responder::alert --json '{"service":"api","metric":"error_rate","value":0.15,"threshold":0.05}'

  # Or wait for the cron check (every 30s)
  # Check pending approvals:
  iii call approval::list-pending --json '{}'
"""
import os, sys, threading, uuid, random
from datetime import datetime, timezone
from iii import CallAction, InitOptions, register_worker

worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="responder"))

def _now(): return datetime.now(timezone.utc).isoformat()

def check_health(payload: dict) -> dict:
    """Cron-triggered health check. Simulates metric collection."""
    error_rate = random.uniform(0.01, 0.20)
    print(f"[responder:cron] health check: error_rate={error_rate:.3f}")
    if error_rate > 0.10:
        alert({"service": "api", "metric": "error_rate", "value": error_rate, "threshold": 0.10})
    return {"ok": True, "error_rate": error_rate}

def alert(payload: dict) -> dict:
    """Handle an alert: start an investigation."""
    incident_id = str(uuid.uuid4())[:8]
    service = payload.get("service", "unknown")
    metric = payload.get("metric", "unknown")
    value = payload or 0
    threshold = payload.get("threshold", 0)
    print(f"[responder:ALERT] {service} {metric}={value} (threshold={threshold})")
    worker.call({"function_id": "state::set", "payload": {
        "scope": "incidents", "key": incident_id,
        "value": {"incident_id": incident_id, "service": service, "metric": metric,
                   "value": value, "threshold": threshold, "status": "investigating",
                   "created_at": _now(), "history": [{"event": "alert_triggered", "at": _now()}]},
    }, "action": CallAction.Void()})
    worker.call({"function_id": "harness::send", "payload": {
        "session_id": f"incident_{incident_id}",
        "message": (
            f"INCIDENT: {service} has {metric}={value} (threshold={threshold}). "
            "Investigate using shell::exec to check logs and system state. "
            "Propose a fix but DO NOT execute it — route the proposed command "
            "through responder::propose_fix for human approval."
        ),
        "options": {
            "functions": {"allow": ["shell::exec", "shell::fs::*", "responder::propose_fix", "state::*"]},
            "max_turns": 15,
        },
    }, "action": CallAction.Void()})
    return {"ok": True, "incident_id": incident_id, "status": "investigating"}

def propose_fix(payload: dict) -> dict:
    """Agent-callable: propose a fix command for human approval."""
    incident_id = payload.get("incident_id")
    command = payload.get("command")
    reason = payload.get("reason", "")
    print(f"[responder] fix proposed for {incident_id}: {command}")
    result = worker.call({"function_id": "state::get", "payload": {"scope": "incidents", "key": incident_id}})
    incident = result or {}
    incident["proposed_fix"] = {"command": command, "reason": reason, "at": _now()}
    incident["status"] = "awaiting_approval"
    incident.setdefault("history", []).append({"event": "fix_proposed", "command": command, "at": _now()})
    worker.call({"function_id": "state::set", "payload": {"scope": "incidents", "key": incident_id, "value": incident}, "action": CallAction.Void()})
    return {"ok": True, "incident_id": incident_id, "status": "awaiting_approval"}

def status(payload: dict) -> dict:
    result = worker.call({"function_id": "state::list", "payload": {"scope": "incidents"}})
    return {"incidents": result if isinstance(result, list) else []}

worker.register_function("responder::alert", alert)
worker.register_function("responder::propose_fix", propose_fix)
worker.register_function("responder::status", status)
worker.register_function("responder::check_health", check_health)
_obs = worker.observe({"function_id": "cron::on-tick", "args": {"expression": "*/30 * * * * *"}}, "responder::check_health")
_obs.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("responder worker: cron health checks + agent investigation + approval gate")
    threading.Event().wait()
