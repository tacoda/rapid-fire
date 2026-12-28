"""Data Lake — store raw data, process on read."""
import os, sys, threading, json, uuid, hashlib
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="lake"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
RAW_SCOPE="lake:raw"
PROCESSED_SCOPE="lake:processed"
def ingest(payload):
    body=payload.get("body",{})
    oid=str(uuid.uuid4())[:8]
    data=body.get("data","")
    obj={"id":oid,"source":body.get("source","unknown"),"format":body.get("format","json"),"data":data,"hash":hashlib.sha256(str(data).encode()).hexdigest()[:16],"ingested_at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":RAW_SCOPE,"key":oid,"value":obj})
    return {"status_code":202,"body":{"object_id":oid,"size":len(str(data))}}
def process(payload):
    q=payload.get("query_params",{})
    oid=q.get("object_id","")
    obj=_s("state::get",{"scope":RAW_SCOPE,"key":oid})
    if not obj: return {"status_code":404,"body":{"error":"not found"}}
    # Schema-on-read: parse and transform
    processed={"id":oid,"source":obj.get("source"),"record_count":len(str(obj.get("data","")).split(",")),"processed_at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":PROCESSED_SCOPE,"key":oid,"value":processed})
    return {"status_code":200,"body":processed}
def list_raw(payload):
    keys=_s("state::list_keys",{"scope":RAW_SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    objs=[]
    for k in ks:
        v=_s("state::get",{"scope":RAW_SCOPE,"key":k})
        if v: objs.append({"id":v["id"],"source":v.get("source"),"format":v.get("format"),"hash":v.get("hash"),"ingested_at":v.get("ingested_at")})
    return {"status_code":200,"body":{"objects":objs,"count":len(objs)}}
worker.register_function("lake::ingest",ingest)
worker.register_function("lake::process",process)
worker.register_function("lake::list",list_raw)
for m,p,f in [("POST","/lake/ingest","lake::ingest"),("GET","/lake/process","lake::process"),("GET","/lake/list","lake::list")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("lake worker: data lake pattern"); threading.Event().wait()
