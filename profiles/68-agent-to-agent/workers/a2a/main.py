"""Agent-to-Agent (A2A) — agents calling other agents.

Agents discover and call each other's functions directly,
enabling complex multi-agent workflows without a central
coordinator.

Functions:
  a2a::register  — register agent capabilities
  a2a::discover  — find agents by capability
  a2a::call      — call another agent's function
  a2a::delegate  — delegate a task to another agent
"""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="a2a"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
AGENTS_SCOPE="a2a:agents"
TASKS_SCOPE="a2a:tasks"
def register(payload):
    body=payload.get("body",{})
    agent_id=body.get("agent_id") or str(uuid.uuid4())[:8]
    agent={"id":agent_id,"name":body.get("name","agent"),"capabilities":body.get("capabilities",[]),"endpoint":body.get("endpoint",""),"registered_at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":AGENTS_SCOPE,"key":agent_id,"value":agent})
    return {"status_code":201,"body":agent}
def discover(payload):
    q=payload.get("query_params",{})
    capability=q.get("capability","")
    keys=_s("state::list_keys",{"scope":AGENTS_SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    matches=[]
    for k in ks:
        agent=_s("state::get",{"scope":AGENTS_SCOPE,"key":k})
        if agent and isinstance(agent,dict):
            if not capability or capability in agent.get("capabilities",[]):
                matches.append(agent)
    return {"status_code":200,"body":{"agents":matches,"count":len(matches)}}
def call(payload):
    body=payload.get("body",{})
    target_agent=body.get("target_agent","")
    function=body.get("function","")
    args=body.get("arguments",{})
    agent=_s("state::get",{"scope":AGENTS_SCOPE,"key":target_agent})
    if not agent:
        return {"status_code":404,"body":{"error":"agent not found"}}
    # In production: call the target agent's function via iii
    call_id=str(uuid.uuid4())[:8]
    result={"call_id":call_id,"from":"a2a","to":target_agent,"function":function,"arguments":args,"result":{"status":"completed","data":f"Result from {target_agent}"},"called_at":datetime.now(timezone.utc).isoformat()}
    return {"status_code":200,"body":result}
def delegate(payload):
    body=payload.get("body",{})
    task=body.get("task","")
    capability=body.get("capability","")
    # Find an agent with the right capability
    d=discover({"query_params":{"capability":capability}})
    agents=d["body"]["agents"]
    if not agents:
        return {"status_code":404,"body":{"error":"no agent with capability","capability":capability}}
    target=agents[0]
    task_id=str(uuid.uuid4())[:8]
    task_entry={"id":task_id,"task":task,"delegated_to":target["id"],"status":"in_progress","created_at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":TASKS_SCOPE,"key":task_id,"value":task_entry})
    return {"status_code":202,"body":{"task_id":task_id,"delegated_to":target["id"],"status":"in_progress"}}
worker.register_function("a2a::register",register)
worker.register_function("a2a::discover",discover)
worker.register_function("a2a::call",call)
worker.register_function("a2a::delegate",delegate)
for m,p,f in [("POST","/a2a/register","a2a::register"),("GET","/a2a/discover","a2a::discover"),("POST","/a2a/call","a2a::call"),("POST","/a2a/delegate","a2a::delegate")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("a2a worker: agent-to-agent communication"); threading.Event().wait()
