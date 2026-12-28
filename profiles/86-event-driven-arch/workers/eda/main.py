"""Event-Driven Architecture — everything is an event."""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="eda"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
EVENTS_SCOPE="eda:events"
PROJECTIONS_SCOPE="eda:projections"
TOPIC="eda:events"
def emit(payload):
    body=payload.get("body",{})
    eid=str(uuid.uuid4())[:8]
    event={"id":eid,"type":body.get("type","unknown"),"data":body.get("data",{}),"at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":EVENTS_SCOPE,"key":eid,"value":event})
    worker.call({"function_id":"iii::durable::publish","payload":{"topic":TOPIC,"data":event}})
    return {"status_code":202,"body":event}
def project(event):
    # Update projections based on event
    etype=event.get("type","")
    proj_key=f"proj:{etype}"
    existing=_s("state::get",{"scope":PROJECTIONS_SCOPE,"key":proj_key})
    count=existing.get("count",0)+1 if existing else 1
    _s("state::set",{"scope":PROJECTIONS_SCOPE,"key":proj_key,"value":{"event_type":etype,"count":count,"last_event":event.get("id"),"at":datetime.now(timezone.utc).isoformat()}})
    return {"ok":True,"projected":etype}
def query(payload):
    q=payload.get("query_params",{})
    etype=q.get("type","")
    keys=_s("state::list_keys",{"scope":PROJECTIONS_SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    projs=[]
    for k in ks:
        v=_s("state::get",{"scope":PROJECTIONS_SCOPE,"key":k})
        if v and (not etype or v.get("event_type")==etype):
            projs.append(v)
    return {"status_code":200,"body":{"projections":projs}}
worker.register_function("eda::emit",emit)
worker.register_function("eda::project",project)
worker.register_function("eda::query",query)
for m,p,f in [("POST","/eda/emit","eda::emit"),("GET","/eda/query","eda::query")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
o=worker.observe({"function_id":"queue::on-message","args":{"topic":TOPIC}},"eda::project"); o.ready(timeout=30)
if __name__=="__main__":
    print("eda worker: event-driven architecture"); threading.Event().wait()
