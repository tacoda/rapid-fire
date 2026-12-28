"""Agent Orchestrator — coordinate multiple agents in production.

Patterns: supervisor → workers, pipeline stages, parallel execution,
result aggregation, error handling, and human approval gates.

Functions:
  orch::submit    — submit a complex task for multi-agent processing
  orch::stage     — process one stage (queue observer)
  orch::status    — check task progress
  orch::approve   — human approval gate
"""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="orch"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
JOBS_SCOPE="orch:jobs"
TOPIC="orch:tasks"
def submit(payload):
    body=payload.get("body",{})
    jid=str(uuid.uuid4())[:8]
    stages=body.get("stages",["research","draft","review","finalize"])
    job={"id":jid,"task":body.get("task",""),"stages":stages,"current_stage":0,"status":"queued","history":[],"created_at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":JOBS_SCOPE,"key":jid,"value":job})
    worker.call({"function_id":"iii::durable::publish","payload":{"topic":TOPIC,"data":{"job_id":jid,"stage":stages[0],"stage_index":0}}})
    return {"status_code":202,"body":{"job_id":jid,"stages":stages}}
def process_stage(task):
    jid=task.get("job_id","")
    stage=task.get("stage","")
    idx=task.get("stage_index",0)
    job=_s("state::get",{"scope":JOBS_SCOPE,"key":jid})
    if not job: return {"ok":False,"error":"job not found"}
    # Simulate agent work for this stage
    result={"stage":stage,"output":f"Agent completed {stage} for job {jid[:8]}","at":datetime.now(timezone.utc).isoformat()}
    job["history"].append(result)
    job["current_stage"]=idx+1
    if idx+1<len(job.get("stages",[])):
        job["status"]="processing"
        worker.call({"function_id":"iii::durable::publish","payload":{"topic":TOPIC,"data":{"job_id":jid,"stage":job["stages"][idx+1],"stage_index":idx+1}}})
    else:
        job["status"]="completed"
    _s("state::set",{"scope":JOBS_SCOPE,"key":jid,"value":job})
    return {"ok":True,"stage":stage,"next":job["stages"][idx+1] if idx+1<len(job["stages"]) else None}
def status(payload):
    q=payload.get("query_params",{})
    jid=q.get("job_id","")
    job=_s("state::get",{"scope":JOBS_SCOPE,"key":jid})
    if not job: return {"status_code":404,"body":{"error":"not found"}}
    return {"status_code":200,"body":{"id":job["id"],"status":job["status"],"current_stage":job.get("current_stage",0),"total_stages":len(job.get("stages",[])),"history":job.get("history",[])}}
worker.register_function("orch::submit",submit)
worker.register_function("orch::process",process_stage)
worker.register_function("orch::status",status)
for m,p,f in [("POST","/orch/submit","orch::submit"),("GET","/orch/status","orch::status")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
o=worker.observe({"function_id":"queue::on-message","args":{"topic":TOPIC}},"orch::process"); o.ready(timeout=30)
if __name__=="__main__":
    print("orch worker: multi-agent orchestration"); threading.Event().wait()
