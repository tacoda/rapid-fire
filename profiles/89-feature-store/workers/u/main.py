"""Feature Store — centralized ML feature storage."""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="features"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="features:store"
def define(payload):
    body=payload.get("body",{})
    fid=body.get("feature_id",str(uuid.uuid4())[:8])
    feature={"id":fid,"name":body.get("name",""),"type":body.get("type","float"),"description":body.get("description",""),"created_at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":f"def:{fid}","value":feature})
    return {"status_code":201,"body":feature}
def write(payload):
    body=payload.get("body",{})
    entity=body.get("entity_id","")
    fid=body.get("feature_id","")
    value=body.get("value",0)
    key=f"val:{entity}:{fid}"
    entry={"entity_id":entity,"feature_id":fid,"value":value,"updated_at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":key,"value":entry})
    return {"status_code":200,"body":entry}
def read(payload):
    q=payload.get("query_params",{})
    entity=q.get("entity_id","")
    keys=_s("state::list_keys",{"scope":SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    features={}
    for k in ks:
        if k.startswith(f"val:{entity}:"):
            v=_s("state::get",{"scope":SCOPE,"key":k})
            if v: features[v.get("feature_id","")]=v.get("value")
    return {"status_code":200,"body":{"entity_id":entity,"features":features}}
worker.register_function("feat::define",define)
worker.register_function("feat::write",write)
worker.register_function("feat::read",read)
for m,p,f in [("POST","/feat/define","feat::define"),("POST","/feat/write","feat::write"),("GET","/feat/read","feat::read")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("features worker: ML feature store"); threading.Event().wait()
