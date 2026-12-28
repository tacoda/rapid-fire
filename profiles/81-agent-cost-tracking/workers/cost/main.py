"""Agent Cost Tracking — monitor LLM spend per agent/task.

Track tokens, cost, latency per function call. Set budgets.
Alert when approaching limits.

Functions:
  cost::record  — record a usage event
  cost::budget  — set/check budget
  cost::report  — cost report by agent/task
  cost::alert   — check if over budget
"""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="cost"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="cost:events"
BUDGET_SCOPE="cost:budgets"
def record(payload):
    body=payload.get("body",{})
    eid=str(uuid.uuid4())[:8]
    cost=body.get("input_tokens",0)*0.00001+body.get("output_tokens",0)*0.00003  # Example pricing
    entry={"id":eid,"agent":body.get("agent","default"),"task":body.get("task",""),"input_tokens":body.get("input_tokens",0),"output_tokens":body.get("output_tokens",0),"cost_usd":round(cost,6),"latency_ms":body.get("latency_ms",0),"at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":eid,"value":entry})
    return {"status_code":201,"body":entry}
def report(payload):
    q=payload.get("query_params",{})
    agent=q.get("agent","")
    keys=_s("state::list_keys",{"scope":SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    events=[]
    for k in ks:
        v=_s("state::get",{"scope":SCOPE,"key":k})
        if v and isinstance(v,dict) and (not agent or v.get("agent")==agent):
            events.append(v)
    total_cost=sum(e.get("cost_usd",0) for e in events)
    total_tokens=sum(e.get("input_tokens",0)+e.get("output_tokens",0) for e in events)
    return {"status_code":200,"body":{"agent":agent or "all","events":len(events),"total_cost_usd":round(total_cost,4),"total_tokens":total_tokens}}
def set_budget(payload):
    body=payload.get("body",{})
    agent=body.get("agent","default")
    budget=body.get("budget_usd",100)
    _s("state::set",{"scope":BUDGET_SCOPE,"key":agent,"value":{"budget_usd":budget,"set_at":datetime.now(timezone.utc).isoformat()}})
    return {"status_code":200,"body":{"agent":agent,"budget_usd":budget}}
def check_budget(payload):
    q=payload.get("query_params",{})
    agent=q.get("agent","default")
    budget_entry=_s("state::get",{"scope":BUDGET_SCOPE,"key":agent})
    budget=budget_entry.get("budget_usd",100) if budget_entry else 100
    r=report({"query_params":{"agent":agent}})
    spent=r["body"]["total_cost_usd"]
    return {"status_code":200,"body":{"agent":agent,"budget_usd":budget,"spent_usd":spent,"remaining_usd":round(budget-spent,4),"over_budget":spent>budget}}
worker.register_function("cost::record",record)
worker.register_function("cost::report",report)
worker.register_function("cost::budget",set_budget)
worker.register_function("cost::check",check_budget)
for m,p,f in [("POST","/cost/record","cost::record"),("GET","/cost/report","cost::report"),("POST","/cost/budget","cost::budget"),("GET","/cost/check","cost::check")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("cost worker: agent spend tracking"); threading.Event().wait()
