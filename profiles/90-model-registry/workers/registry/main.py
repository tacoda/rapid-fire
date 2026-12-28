"""Model Registry — version control for ML models."""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="registry"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="registry:models"
def register_model(payload):
    body=payload.get("body",{})
    mid=str(uuid.uuid4())[:8]
    version=body.get("version","1.0.0")
    model={"id":mid,"name":body.get("name",""),"version":version,"artifact":body.get("artifact",""),"metrics":body.get("metrics",{}),"stage":"staging","created_at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":f"{body.get('name','')}:{version}","value":model})
    return {"status_code":201,"body":model}
def promote(payload):
    body=payload.get("body",{})
    name=body.get("name","")
    version=body.get("version","")
    stage=body.get("stage","production")
    key=f"{name}:{version}"
    model=_s("state::get",{"scope":SCOPE,"key":key})
    if not model: return {"status_code":404,"body":{"error":"not found"}}
    model["stage"]=stage
    model["promoted_at"]=datetime.now(timezone.utc).isoformat()
    _s("state::set",{"scope":SCOPE,"key":key,"value":model})
    return {"status_code":200,"body":model}
def list_models(payload):
    q=payload.get("query_params",{})
    stage=q.get("stage","")
    keys=_s("state::list_keys",{"scope":SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    models=[]
    for k in ks:
        v=_s("state::get",{"scope":SCOPE,"key":k})
        if v and (not stage or v.get("stage")==stage):
            models.append(v)
    return {"status_code":200,"body":{"models":models,"count":len(models)}}
worker.register_function("reg::register",register_model)
worker.register_function("reg::promote",promote)
worker.register_function("reg::list",list_models)
for m,p,f in [("POST","/reg/register","reg::register"),("POST","/reg/promote","reg::promote"),("GET","/reg/list","reg::list")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("registry worker: model versioning"); threading.Event().wait()
