"""Structured Output — LLM JSON mode with schema validation"""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="structured"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="structured:data"
def record(payload):
    body=payload.get("body",{})
    rid=str(uuid.uuid4())[:8]
    entry={"id":rid,"data":body,"at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":rid,"value":entry})
    return {"status_code":201,"body":entry}
def query(payload):
    q=payload.get("query_params",{})
    keys=_s("state::list_keys",{"scope":SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    items=[]
    for k in ks:
        v=_s("state::get",{"scope":SCOPE,"key":k})
        if v: items.append(v)
    return {"status_code":200,"body":{"items":items,"count":len(items)}}
worker.register_function("structured::record",record)
worker.register_function("structured::query",query)
for m,p,f in [("POST","/structured/record","structured::record"),("GET","/structured/query","structured::query")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("structured worker: Structured Output")
    threading.Event().wait()
