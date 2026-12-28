"""Health Checks — liveness and readiness probes.

Liveness: is the worker alive? (restart if failing)
Readiness: can the worker serve traffic? (remove from load balancer if not)
Startup: has the worker finished initializing?

Functions:
  health::liveness   — is the process alive?
  health::readiness  — can it serve traffic?
  health::startup    — has it finished starting?
  health::dependencies — check downstream deps
"""
import os, sys, threading, json, time
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="health"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
START_TIME=datetime.now(timezone.utc)
SCOPE="health:status"
def liveness(payload):
    return {"status_code":200,"body":{"status":"alive","uptime_seconds":(datetime.now(timezone.utc)-START_TIME).total_seconds()}}
def readiness(payload):
    # Check if we can reach state worker
    try:
        _s("state::get",{"scope":"health","key":"probe"})
        ready=True
    except Exception:
        ready=False
    status="ready" if ready else "not_ready"
    code=200 if ready else 503
    return {"status_code":code,"body":{"status":status,"dependencies":{"state":ready}}}
def startup(payload):
    elapsed=(datetime.now(timezone.utc)-START_TIME).total_seconds()
    started=elapsed>2  # Simulate 2s startup time
    code=200 if started else 503
    return {"status_code":code,"body":{"status":"started" if started else "starting","elapsed_seconds":elapsed}}
def dependencies(payload):
    deps={}
    try:
        _s("state::get",{"scope":"health","key":"probe"})
        deps["state"]="ok"
    except Exception:
        deps["state"]="error"
    all_ok=all(v=="ok" for v in deps.values())
    code=200 if all_ok else 503
    return {"status_code":code,"body":{"dependencies":deps,"healthy":all_ok}}
worker.register_function("health::liveness",liveness)
worker.register_function("health::readiness",readiness)
worker.register_function("health::startup",startup)
worker.register_function("health::dependencies",dependencies)
for m,p,f in [("GET","/health/live","health::liveness"),("GET","/health/ready","health::readiness"),("GET","/health/startup","health::startup"),("GET","/health/deps","health::dependencies")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("health worker: liveness, readiness, startup probes"); threading.Event().wait()
