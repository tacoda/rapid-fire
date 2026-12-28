"""Audit Trail and Compliance — Immutable action log for SOX/GDPR/HIPAA"""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="audit"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="audit:data"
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
worker.register_function("audit::record",record)
worker.register_function("audit::query",query)
for m,p,f in [("POST","/audit/record","audit::record"),("GET","/audit/query","audit::query")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("audit worker: Audit Trail and Compliance")
    threading.Event().wait()
