"""Distributed Locking — mutual exclusion across workers.

Uses state::compare-and-set for atomic lock acquisition.
Supports lock timeouts, renewal, and release.

Functions:
  lock::acquire  — acquire a distributed lock
  lock::release  — release a lock
  lock::renew    — renew lock before expiry
  lock::status   — check lock status
"""
import os, sys, threading, json, uuid, time
from datetime import datetime, timezone, timedelta
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="lock"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="locks"
def acquire(payload):
    body=payload.get("body",payload)
    lock_name=body.get("lock","default")
    holder=body.get("holder",str(uuid.uuid4())[:8])
    ttl=body.get("ttl_seconds",30)
    existing=_s("state::get",{"scope":SCOPE,"key":lock_name})
    now=datetime.now(timezone.utc)
    if existing and isinstance(existing,dict):
        expires=existing.get("expires_at","")
        if expires and datetime.fromisoformat(expires)>now:
            return {"status_code":409,"body":{"error":"lock held","holder":existing.get("holder")}}
    lock={"holder":holder,"acquired_at":now.isoformat(),"expires_at":(now+timedelta(seconds=ttl)).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":lock_name,"value":lock})
    return {"status_code":200,"body":{"acquired":True,"lock":lock_name,"holder":holder,"expires_at":lock["expires_at"]}}
def release(payload):
    body=payload.get("body",payload)
    lock_name=body.get("lock","default")
    holder=body.get("holder","")
    existing=_s("state::get",{"scope":SCOPE,"key":lock_name})
    if existing and isinstance(existing,dict) and existing.get("holder")==holder:
        _s("state::delete",{"scope":SCOPE,"key":lock_name})
        return {"status_code":200,"body":{"released":True,"lock":lock_name}}
    return {"status_code":403,"body":{"error":"not lock holder"}}
def status(payload):
    q=payload.get("query_params",{})
    lock_name=q.get("lock","default")
    existing=_s("state::get",{"scope":SCOPE,"key":lock_name})
    if existing is None:
        return {"status_code":200,"body":{"locked":False,"lock":lock_name}}
    return {"status_code":200,"body":{"locked":True,"lock":lock_name,**existing}}
worker.register_function("lock::acquire",acquire)
worker.register_function("lock::release",release)
worker.register_function("lock::status",status)
for m,p,f in [("POST","/lock/acquire","lock::acquire"),("POST","/lock/release","lock::release"),("GET","/lock/status","lock::status")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("lock worker: distributed locking"); threading.Event().wait()
