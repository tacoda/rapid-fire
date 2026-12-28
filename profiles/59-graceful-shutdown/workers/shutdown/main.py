"""Graceful Shutdown — drain and finish in-flight work.

On shutdown signal: stop accepting new work, finish in-flight
requests, close connections cleanly, then exit.

Functions:
  shutdown::initiate  — begin graceful shutdown
  shutdown::status    — check shutdown progress
  shutdown::drain     — drain queue before exit
"""
import os, sys, threading, json, time, signal
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="shutdown"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="shutdown:status"
shutdown_initiated=False
in_flight=0
def initiate(payload):
    global shutdown_initiated
    shutdown_initiated=True
    _s("state::set",{"scope":SCOPE,"key":"status","value":{"phase":"draining","initiated_at":datetime.now(timezone.utc).isoformat()}})
    return {"status_code":200,"body":{"status":"draining","message":"stop accepting new work, finishing in-flight"}}
def status(payload):
    s=_s("state::get",{"scope":SCOPE,"key":"status"})
    return {"status_code":200,"body":{"shutdown_initiated":shutdown_initiated,"in_flight":in_flight,"state":s}}
def drain(payload):
    # Simulate draining: wait for in-flight to reach 0
    global in_flight
    drained=0
    while in_flight>0 and drained<30:
        time.sleep(1)
        drained+=1
    _s("state::set",{"scope":SCOPE,"key":"status","value":{"phase":"drained","drained_at":datetime.now(timezone.utc).isoformat()}})
    return {"ok":True,"drained_seconds":drained}
def work(payload):
    global in_flight
    if shutdown_initiated:
        return {"status_code":503,"body":{"error":"shutting down"}}
    in_flight+=1
    time.sleep(2)  # Simulate work
    in_flight-=1
    return {"status_code":200,"body":{"done":True}}
worker.register_function("shutdown::initiate",initiate)
worker.register_function("shutdown::status",status)
worker.register_function("shutdown::drain",drain)
worker.register_function("shutdown::work",work)
for m,p,f in [("POST","/shutdown/initiate","shutdown::initiate"),("GET","/shutdown/status","shutdown::status"),("POST","/shutdown/drain","shutdown::drain"),("POST","/shutdown/work","shutdown::work")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("shutdown worker: graceful shutdown pattern"); threading.Event().wait()
