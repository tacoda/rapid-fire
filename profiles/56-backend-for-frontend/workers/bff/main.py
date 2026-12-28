"""Backend for Frontend (BFF) — tailored APIs per client.

Each client type (web, mobile, IoT) gets its own BFF that
aggregates and transforms data from backend services into
exactly what that client needs.

Functions:
  bff::web      — web-optimized API (full data, nested)
  bff::mobile   — mobile-optimized API (minimal data, fast)
  bff::iot      — IoT-optimized API (tiny payloads)
"""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="bff"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="bff:data"
def _get_data():
    keys=_s("state::list_keys",{"scope":SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    items=[]
    for k in ks:
        v=_s("state::get",{"scope":SCOPE,"key":k})
        if v: items.append(v)
    return items
def web(payload):
    items=_get_data()
    return {"status_code":200,"body":{"items":items,"meta":{"total":len(items),"page":1,"client":"web"}}}
def mobile(payload):
    items=_get_data()
    minimal=[{"id":i.get("id"),"name":i.get("name")} for i in items if isinstance(i,dict)]
    return {"status_code":200,"body":{"items":minimal,"client":"mobile"}}
def iot(payload):
    items=_get_data()
    tiny=[{"i":i.get("id"),"v":i.get("value",0)} for i in items if isinstance(i,dict)]
    return {"status_code":200,"body":{"d":tiny,"c":"iot"}}
def seed(payload):
    body=payload.get("body",payload)
    item_id=str(uuid.uuid4())[:8]
    item={"id":item_id,**body,"created_at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":item_id,"value":item})
    return {"status_code":201,"body":item}
worker.register_function("bff::web",web)
worker.register_function("bff::mobile",mobile)
worker.register_function("bff::iot",iot)
worker.register_function("bff::seed",seed)
for m,p,f in [("GET","/bff/web","bff::web"),("GET","/bff/mobile","bff::mobile"),("GET","/bff/iot","bff::iot"),("POST","/bff/seed","bff::seed")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("bff worker: backend-for-frontend pattern"); threading.Event().wait()
