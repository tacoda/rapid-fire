"""Production Monitoring — logs + metrics + traces + alerts.

Unified observability: collect logs, metrics, and traces.
Set up alerts on thresholds. Dashboard-ready.

Functions:
  obs::log      — record a log event
  obs::metric   — record a metric
  obs::trace    — record a trace span
  obs::alert    — check alert conditions
  obs::dashboard — get dashboard data
"""
import os, sys, threading, json, uuid, time
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="obs"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
LOGS="obs:logs"; METRICS="obs:metrics"; TRACES="obs:traces"; ALERTS="obs:alerts"
def log(payload):
    body=payload.get("body",{})
    lid=str(uuid.uuid4())[:8]
    entry={"id":lid,"level":body.get("level","info"),"message":body.get("message",""),"service":body.get("service","unknown"),"at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":LOGS,"key":lid,"value":entry})
    return {"status_code":201,"body":entry}
def metric(payload):
    body=payload.get("body",{})
    mid=str(uuid.uuid4())[:8]
    entry={"id":mid,"name":body.get("name",""),"value":body.get("value",0),"type":body.get("type","gauge"),"tags":body.get("tags",{}),"at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":METRICS,"key":f"{body.get('name','')}:{mid}","value":entry})
    return {"status_code":201,"body":entry}
def trace(payload):
    body=payload.get("body",{})
    tid=str(uuid.uuid4())[:8]
    entry={"id":tid,"span":body.get("span",""),"duration_ms":body.get("duration_ms",0),"status":body.get("status","ok"),"at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":TRACES,"key":tid,"value":entry})
    return {"status_code":201,"body":entry}
def alert(payload):
    q=payload.get("query_params",{})
    metric_name=q.get("metric","")
    threshold=float(q.get("threshold",100))
    keys=_s("state::list_keys",{"scope":METRICS})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    latest=None
    for k in ks:
        if k.startswith(f"{metric_name}:"):
            v=_s("state::get",{"scope":METRICS,"key":k})
            if v and (not latest or v.get("at","")>latest.get("at","")):
                latest=v
    if latest and latest.get("value",0)>threshold:
        aid=str(uuid.uuid4())[:8]
        alert_entry={"id":aid,"metric":metric_name,"value":latest["value"],"threshold":threshold,"severity":"critical","at":datetime.now(timezone.utc).isoformat()}
        _s("state::set",{"scope":ALERTS,"key":aid,"value":alert_entry})
        return {"status_code":200,"body":{"alert":True,"alert_id":aid,**alert_entry}}
    return {"status_code":200,"body":{"alert":False,"latest":latest}}
def dashboard(payload):
    logs_keys=_s("state::list_keys",{"scope":LOGS})
    metrics_keys=_s("state::list_keys",{"scope":METRICS})
    traces_keys=_s("state::list_keys",{"scope":TRACES})
    alerts_keys=_s("state::list_keys",{"scope":ALERTS})
    lk=logs_keys.get("keys",[]) if isinstance(logs_keys,dict) else []
    mk=metrics_keys.get("keys",[]) if isinstance(metrics_keys,dict) else []
    tk=traces_keys.get("keys",[]) if isinstance(traces_keys,dict) else []
    ak=alerts_keys.get("keys",[]) if isinstance(alerts_keys,dict) else []
    return {"status_code":200,"body":{"logs_count":len(lk),"metrics_count":len(mk),"traces_count":len(tk),"alerts_count":len(ak),"healthy":len(ak)==0}}
worker.register_function("obs::log",log)
worker.register_function("obs::metric",metric)
worker.register_function("obs::trace",trace)
worker.register_function("obs::alert",alert)
worker.register_function("obs::dashboard",dashboard)
for m,p,f in [("POST","/obs/log","obs::log"),("POST","/obs/metric","obs::metric"),("POST","/obs/trace","obs::trace"),("GET","/obs/alert","obs::alert"),("GET","/obs/dashboard","obs::dashboard")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("obs worker: production observability"); threading.Event().wait()
