"""Internal Business Workflows — business workflow on iii."""
import os, sys, threading, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="internal"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="internal:data"
def submit(payload):
    body=payload.get("body",{})
    rid=str(uuid.uuid4())[:8]
    entry={"id":rid,"data":body,"status":"submitted","at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":rid,"value":entry})
    return {"status_code":202,"body":entry}
def status(payload):
    q=payload.get("query_params",{})
    rid=q.get("id","")
    v=_s("state::get",{"scope":SCOPE,"key":rid})
    if v is None: return {"status_code":404,"body":{"error":"not found"}}
    return {"status_code":200,"body":v}
def list_all(payload):
    keys=_s("state::list_keys",{"scope":SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    items=[]
    for k in ks:
        v=_s("state::get",{"scope":SCOPE,"key":k})
        if v: items.append(v)
    return {"status_code":200,"body":{"items":items,"count":len(items)}}
worker.register_function("internal::submit",submit)
worker.register_function("internal::status",status)
worker.register_function("internal::list",list_all)
for m,p,f in [("POST","/internal/submit","internal::submit"),("GET","/internal/status","internal::status"),("GET","/internal/list","internal::list")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("internal worker: Internal Business Workflows")
    threading.Event().wait()
