"""Human-in-the-Loop — agent escalates when confidence is low.

Agent processes task, checks confidence. If below threshold,
escalates to human approval queue. Human approves/rejects.

Functions:
  handoff::process  — agent processes with confidence check
  handoff::escalate — escalate to human
  handoff::approve  — human approves
  handoff::reject   — human rejects
  handoff::status   — check handoff status
"""
import os, sys, threading, json, uuid, random
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="handoff"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="handoff:cases"
TOPIC="handoff:queue"
def process(payload):
    body=payload.get("body",{})
    cid=str(uuid.uuid4())[:8]
    confidence=random.uniform(0.3,0.99)
    case={"id":cid,"task":body.get("task",""),"confidence":round(confidence,2),"status":"processing","created_at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":cid,"value":case})
    if confidence<0.7:
        case["status"]="pending_human"
        worker.call({"function_id":"iii::durable::publish","payload":{"topic":TOPIC,"data":{"case_id":cid,"reason":f"low confidence: {round(confidence,2)}"}}})
        _s("state::set",{"scope":SCOPE,"key":cid,"value":case})
        return {"status_code":202,"body":{"case_id":cid,"status":"escalated","confidence":round(confidence,2)}}
    case["status"]="auto_approved"
    case["result"]="Agent completed with high confidence"
    _s("state::set",{"scope":SCOPE,"key":cid,"value":case})
    return {"status_code":200,"body":{"case_id":cid,"status":"auto_approved","confidence":round(confidence,2)}}
def approve(payload):
    body=payload.get("body",{})
    cid=body.get("case_id","")
    case=_s("state::get",{"scope":SCOPE,"key":cid})
    if not case: return {"status_code":404,"body":{"error":"not found"}}
    case["status"]="human_approved"
    case["human_decision"]="approved"
    case["result"]="Human approved, agent proceeds"
    case["decided_at"]=datetime.now(timezone.utc).isoformat()
    _s("state::set",{"scope":SCOPE,"key":cid,"value":case})
    return {"status_code":200,"body":case}
def reject(payload):
    body=payload.get("body",{})
    cid=body.get("case_id","")
    reason=body.get("reason","")
    case=_s("state::get",{"scope":SCOPE,"key":cid})
    if not case: return {"status_code":404,"body":{"error":"not found"}}
    case["status"]="human_rejected"
    case["human_decision"]="rejected"
    case["rejection_reason"]=reason
    case["decided_at"]=datetime.now(timezone.utc).isoformat()
    _s("state::set",{"scope":SCOPE,"key":cid,"value":case})
    return {"status_code":200,"body":case}
def status(payload):
    q=payload.get("query_params",{})
    cid=q.get("case_id","")
    case=_s("state::get",{"scope":SCOPE,"key":cid})
    if not case: return {"status_code":404,"body":{"error":"not found"}}
    return {"status_code":200,"body":case}
worker.register_function("handoff::process",process)
worker.register_function("handoff::approve",approve)
worker.register_function("handoff::reject",reject)
worker.register_function("handoff::status",status)
for m,p,f in [("POST","/handoff/process","handoff::process"),("POST","/handoff/approve","handoff::approve"),("POST","/handoff/reject","handoff::reject"),("GET","/handoff/status","handoff::status")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("handoff worker: human-in-the-loop"); threading.Event().wait()
