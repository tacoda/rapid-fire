"""Agent Supervisor — one agent manages others.

Supervisor receives a goal, decomposes it, spawns sub-agents
for each subtask, collects results, and synthesizes the final answer.

Functions:
  sup::goal      — submit a goal for supervised execution
  sup::decompose — break goal into subtasks (queue observer)
  sup::execute   — execute a subtask (simulated sub-agent)
  sup::synthesize — combine subtask results
  sup::status    — check goal progress
"""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="sup"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
GOALS_SCOPE="sup:goals"
TOPIC="sup:subtasks"
def submit_goal(payload):
    body=payload.get("body",{})
    gid=str(uuid.uuid4())[:8]
    goal={"id":gid,"goal":body.get("goal",""),"status":"decomposing","subtasks":[],"results":[],"created_at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":GOALS_SCOPE,"key":gid,"value":goal})
    # Decompose into subtasks
    subtasks=[f"research {body.get('goal','')[:30]}",f"analyze {body.get('goal','')[:30]}",f"synthesize {body.get('goal','')[:30]}"]
    for i,st in enumerate(subtasks):
        worker.call({"function_id":"iii::durable::publish","payload":{"topic":TOPIC,"data":{"goal_id":gid,"subtask":st,"index":i}}})
    goal["subtasks"]=subtasks
    goal["status"]="executing"
    _s("state::set",{"scope":GOALS_SCOPE,"key":gid,"value":goal})
    return {"status_code":202,"body":{"goal_id":gid,"subtasks":subtasks}}
def execute_subtask(task):
    gid=task.get("goal_id","")
    subtask=task.get("subtask","")
    idx=task.get("index",0)
    goal=_s("state::get",{"scope":GOALS_SCOPE,"key":gid})
    if not goal: return {"ok":False}
    result={"subtask":subtask,"index":idx,"output":f"Sub-agent result for: {subtask}","at":datetime.now(timezone.utc).isoformat()}
    goal["results"].append(result)
    if len(goal["results"])>=len(goal.get("subtasks",[])):
        goal["status"]="completed"
        goal["final_answer"]=f"Supervisor synthesized: {goal.get('goal','')} — based on {len(result)} sub-agent results"
    _s("state::set",{"scope":GOALS_SCOPE,"key":gid,"value":goal})
    return {"ok":True,"subtask":subtask}
def status(payload):
    q=payload.get("query_params",{})
    gid=q.get("goal_id","")
    goal=_s("state::get",{"scope":GOALS_SCOPE,"key":gid})
    if not goal: return {"status_code":404,"body":{"error":"not found"}}
    return {"status_code":200,"body":goal}
worker.register_function("sup::goal",submit_goal)
worker.register_function("sup::execute",execute_subtask)
worker.register_function("sup::status",status)
for m,p,f in [("POST","/sup/goal","sup::goal"),("GET","/sup/status","sup::status")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
o=worker.observe({"function_id":"queue::on-message","args":{"topic":TOPIC}},"sup::execute"); o.ready(timeout=30)
if __name__=="__main__":
    print("sup worker: supervisor agent pattern"); threading.Event().wait()
