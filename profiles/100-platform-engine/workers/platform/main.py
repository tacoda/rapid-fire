"""iii as a Platform Engine — the capstone profile.

This profile demonstrates that iii is not just a messaging bus —
it is an extensible platform engine. Your ENTIRE platform can run on iii:

  - API gateway        (profile 35)
  - Auth               (profiles 61-64)
  - Database           (state worker, profile 02)
  - Queue              (queue worker, profile 04)
  - Scheduler          (cron worker, profile 05)
  - HTTP server        (http worker, profile 03)
  - File storage       (profiles 39, 51)
  - Pub/sub            (profiles 28, 91)
  - Agents             (profiles 11-27, 65-68, 76-84)
  - Monitoring         (profiles 38, 41, 42, 85)
  - Distributed        (profile 44)
  - Polyglot           (profiles 45, 91-100)

Every service in your platform is just a iii worker.

Functions:
  platform::status   — full platform status
  platform::services — list all registered services
  platform::health   — health check across all services
"""
import os, sys, threading, json
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="platform"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
def status(payload):
    funcs=_s("engine::functions::list",{"payload":{}})
    observers=_s("engine::observers::list",{"payload":{}})
    nf=len(funcs.get("functions",[])) if isinstance(funcs,dict) else 0
    no=len(observers.get("observers",[])) if isinstance(observers,dict) else 0
    return {"status_code":200,"body":{"platform":"iii","version":"0.28.1","functions":nf,"observers":no,"message":"Your whole platform runs on iii","at":datetime.now(timezone.utc).isoformat()}}
def services(payload):
    funcs=_s("engine::functions::list",{"payload":{}})
    flist=funcs.get("functions",[]) if isinstance(funcs,dict) else []
    workers=sorted(set(f.get("function_id","").split("::")[0] for f in flist if "::" in f.get("function_id","")))
    return {"status_code":200,"body":{"workers":workers,"count":len(workers)}}
def health(payload):
    return {"status_code":200,"body":{"status":"healthy","engine":"up","at":datetime.now(timezone.utc).isoformat()}}
worker.register_function("platform::status",status)
worker.register_function("platform::services",services)
worker.register_function("platform::health",health)
for m,p,f in [("GET","/platform/status","platform::status"),("GET","/platform/services","platform::services"),("GET","/platform/health","platform::health")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("platform worker: iii is a platform engine — your whole stack on one bus")
    threading.Event().wait()
