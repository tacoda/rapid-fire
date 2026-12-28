"""Bulkhead — resource isolation pattern.

Separate thread pools / connection pools / rate limits per
dependency. A failure in one bulkhead doesn't exhaust resources
for others.

Functions:
  bulkhead::call   — call a dependency through its bulkhead
  bulkhead::status — check bulkhead health
  bulkhead::reset  — reset a tripped bulkhead
"""
import os, sys, threading, json, time, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="bulkhead"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="bulkhead:status"
# Simulated bulkheads with different capacities
BULKHEADS={"payments":{"max":3,"current":0,"tripped":False},"shipping":{"max":5,"current":0,"tripped":False},"notifications":{"max":10,"current":0,"tripped":False}}
def call(payload):
    body=payload.get("body",payload)
    dep=body.get("dependency","payments")
    if dep not in BULKHEADS:
        return {"status_code":400,"body":{"error":"unknown dependency"}}
    bh=BULKHEADS[dep]
    if bh["tripped"]:
        return {"status_code":503,"body":{"error":"bulkhead tripped","dependency":dep}}
    if bh["current"]>=bh["max"]:
        bh["tripped"]=True
        _s("state::set",{"scope":SCOPE,"key":dep,"value":{"tripped":True,"at":datetime.now(timezone.utc).isoformat()}})
        return {"status_code":429,"body":{"error":"bulkhead full","dependency":dep,"max":bh["max"]}}
    bh["current"]+=1
    time.sleep(0.5)  # Simulate work
    bh["current"]-=1
    return {"status_code":200,"body":{"ok":True,"dependency":dep,"in_flight":bh["current"]}}
def status(payload):
    return {"status_code":200,"body":{"bulkheads":{k:{"max":v["max"],"current":v["current"],"tripped":v["tripped"]} for k,v in BULKHEADS.items()}}}
def reset(payload):
    body=payload.get("body",payload)
    dep=body.get("dependency","payments")
    if dep in BULKHEADS:
        BULKHEADS[dep]["tripped"]=False
        BULKHEADS[dep]["current"]=0
    return {"status_code":200,"body":{"reset":dep}}
worker.register_function("bulkhead::call",call)
worker.register_function("bulkhead::status",status)
worker.register_function("bulkhead::reset",reset)
for m,p,f in [("POST","/bulkhead/call","bulkhead::call"),("GET","/bulkhead/status","bulkhead::status"),("POST","/bulkhead/reset","bulkhead::reset")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("bulkhead worker: resource isolation pattern"); threading.Event().wait()
