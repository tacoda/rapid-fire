"""Strangler Fig — incremental legacy migration.

New features go to the new system. Old features are gradually
migrated. A routing layer directs traffic to old or new based
on what's been migrated.

Functions:
  strangler::route   — route request to legacy or new system
  strangler::migrate — mark a feature as migrated
  strangler::status  — check migration status
"""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="strangler"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="strangler:features"
def route(payload):
    q=payload.get("query_params",{})
    body=payload.get("body",{})
    feature=q.get("feature") or body.get("feature","default")
    migrated=_s("state::get",{"scope":SCOPE,"key":feature})
    if migrated and isinstance(migrated,dict) and migrated.get("migrated"):
        result={"system":"new","feature":feature,"data":body,"handled_by":"strangler-new"}
    else:
        result={"system":"legacy","feature":feature,"data":body,"handled_by":"strangler-legacy"}
    return {"status_code":200,"body":result}
def migrate(payload):
    body=payload.get("body",payload)
    feature=body.get("feature","default")
    entry={"feature":feature,"migrated":True,"migrated_at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":feature,"value":entry})
    return {"status_code":200,"body":{"migrated":feature}}
def status(payload):
    keys=_s("state::list_keys",{"scope":SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    features=[]
    for k in ks:
        v=_s("state::get",{"scope":SCOPE,"key":k})
        if v: features.append(v)
    return {"status_code":200,"body":{"features":features,"migrated_count":len(features)}}
worker.register_function("strangler::route",route)
worker.register_function("strangler::migrate",migrate)
worker.register_function("strangler::status",status)
for m,p,f in [("POST","/strangler/route","strangler::route"),("POST","/strangler/migrate","strangler::migrate"),("GET","/strangler/status","strangler::status")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("strangler worker: strangler fig migration"); threading.Event().wait()
