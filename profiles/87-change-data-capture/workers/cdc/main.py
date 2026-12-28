"""Change Data Capture — stream database changes as events."""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="cdc"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
CHANGES_SCOPE="cdc:changes"
TOPIC="cdc:stream"
def capture(payload):
    body=payload.get("body",{})
    cid=str(uuid.uuid4())[:8]
    change={"id":cid,"table":body.get("table",""),"operation":body.get("operation","INSERT"),"row":body.get("row",{}),"at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":CHANGES_SCOPE,"key":cid,"value":change})
    worker.call({"function_id":"iii::durable::publish","payload":{"topic":TOPIC,"data":change}})
    return {"status_code":202,"body":change}
def replay(change):
    # Downstream consumers process the change
    return {"ok":True,"replayed":change.get("id")}
def stream(payload):
    q=payload.get("query_params",{})
    table=q.get("table","")
    keys=_s("state::list_keys",{"scope":CHANGES_SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    changes=[]
    for k in ks:
        v=_s("state::get",{"scope":CHANGES_SCOPE,"key":k})
        if v and (not table or v.get("table")==table):
            changes.append(v)
    return {"status_code":200,"body":{"changes":changes,"count":len(changes)}}
worker.register_function("cdc::capture",capture)
worker.register_function("cdc::replay",replay)
worker.register_function("cdc::stream",stream)
for m,p,f in [("POST","/cdc/capture","cdc::capture"),("GET","/cdc/stream","cdc::stream")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
o=worker.observe({"function_id":"queue::on-message","args":{"topic":TOPIC}},"cdc::replay"); o.ready(timeout=30)
if __name__=="__main__":
    print("cdc worker: change data capture"); threading.Event().wait()
