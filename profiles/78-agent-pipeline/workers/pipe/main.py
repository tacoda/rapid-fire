"""Agent Pipeline — stages pass state to next stage.

Like a CI pipeline but for agents: each stage is an agent
that transforms the state and passes it forward.

Functions:
  pipe::start   — start a pipeline run
  pipe::stage   — execute one stage (queue observer)
  pipe::status  — check pipeline status
"""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="pipe"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
RUNS_SCOPE="pipe:runs"
TOPIC="pipe:stages"
def start(payload):
    body=payload.get("body",{})
    rid=str(uuid.uuid4())[:8]
    stages=body.get("stages",["ingest","analyze","generate","review"])
    run={"id":rid,"input":body.get("input",""),"stages":stages,"current":0,"state":{"input":body.get("input","")},"status":"running","history":[],"created_at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":RUNS_SCOPE,"key":rid,"value":run})
    worker.call({"function_id":"iii::durable::publish","payload":{"topic":TOPIC,"data":{"run_id":rid,"stage":stages[0],"index":0}}})
    return {"status_code":202,"body":{"run_id":rid,"stages":stages}}
def run_stage(task):
    rid=task.get("run_id","")
    stage=task.get("stage","")
    idx=task.get("index",0)
    run=_s("state::get",{"scope":RUNS_SCOPE,"key":rid})
    if not run: return {"ok":False}
    # Agent transforms state
    run["state"][f"{stage}_output"]=f"{stage} processed: {str(run['state'].get('input',''))[:50]}"
    run["state"]["current_stage"]=stage
    run["history"].append({"stage":stage,"at":datetime.now(timezone.utc).isoformat()})
    run["current"]=idx+1
    if idx+1<len(run["stages"]):
        worker.call({"function_id":"iii::durable::publish","payload":{"topic":TOPIC,"data":{"run_id":rid,"stage":run["stages"][idx+1],"index":idx+1}}})
    else:
        run["status"]="completed"
        run["output"]=run["state"]
    _s("state::set",{"scope":RUNS_SCOPE,"key":rid,"value":run})
    return {"ok":True,"stage":stage}
def status(payload):
    q=payload.get("query_params",{})
    rid=q.get("run_id","")
    run=_s("state::get",{"scope":RUNS_SCOPE,"key":rid})
    if not run: return {"status_code":404,"body":{"error":"not found"}}
    return {"status_code":200,"body":run}
worker.register_function("pipe::start",start)
worker.register_function("pipe::stage",run_stage)
worker.register_function("pipe::status",status)
for m,p,f in [("POST","/pipe/start","pipe::start"),("GET","/pipe/status","pipe::status")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
o=worker.observe({"function_id":"queue::on-message","args":{"topic":TOPIC}},"pipe::stage"); o.ready(timeout=30)
if __name__=="__main__":
    print("pipe worker: agent pipeline stages"); threading.Event().wait()
