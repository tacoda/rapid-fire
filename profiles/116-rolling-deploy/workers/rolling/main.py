"""Deploy Strategies — rolling, blue-green, canary, A/B"""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="rolling"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="rolling:data"

def record(payload):
    body=payload.get("body",{})
    rid=str(uuid.uuid4())[:8]
    entry={"id":rid,"data":body,"at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":rid,"value":entry})
    return {"status_code":201,"body":entry}

def query(payload):
    keys=_s("state::list_keys",{"scope":SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    items=[]
    for k in ks:
        v=_s("state::get",{"scope":SCOPE,"key":k})
        if v: items.append(v)
    return {"status_code":200,"body":{"items":items,"count":len(items)}}

STRATEGIES={
 "rolling":{"how":"replace instances one at a time, health-check (58) before next","when":"default for stateless workers","risk":"low"},
 "blue-green":{"how":"full parallel green set, switch traffic, keep blue warm for instant rollback (123)","when":"need instant revert","risk":"medium (2x resources)"},
 "canary":{"how":"route small % of traffic to new version, watch observation data (38/41/85/129), ramp","when":"you have good metrics","risk":"low if % small"},
 "a-b":{"how":"route by segment/cookie, compare analytics (108/129), keep winner","when":"feature/pricing/UX decisions","risk":"medium (needs analytics)"},
}

def strategies(payload):
    return {"status_code":200,"body":{"strategies":STRATEGIES,
        "note":"on iii cloud, deploy/rollback (121-124) does the mechanics; the strategy lives in how you route calls (gateway 35/44 or a proxy in front of http)"}}

def plan(payload):
    body=payload.get("body",{})
    name=body.get("strategy","rolling")
    s=STRATEGIES.get(name)
    if not s: return {"status_code":400,"body":{"error":"unknown strategy","known":list(STRATEGIES)}}
    steps=["build new version (iii build --publish)","deploy to target instances"]
    if name=="rolling": steps+=["health-check each instance (58) before replacing next","drain old instance (59 graceful shutdown)"]
    if name=="blue-green": steps+=["deploy full green set","smoke-test green","switch traffic at gateway","keep blue warm; rollback = switch back"]
    if name=="canary": steps+=[f"route {body.get('percent',10)}% of traffic to new version","watch metrics/traces (38/41/85/129)","ramp 10->50->100 or roll back"]
    if name=="a-b": steps+=[f"route by {body.get('split','segment')} to A/B","compare analytics (108/129)","keep winner, retire loser"]
    return {"status_code":200,"body":{"strategy":name,"steps":steps,**s}}

worker.register_function("rolling::record",record)
worker.register_function("rolling::query",query)
worker.register_function("deploy::strategies",strategies)
worker.register_function("deploy::plan",plan)
routes=[("POST","/rolling/record","rolling::record"),("GET","/rolling/query","rolling::query"),
        ("GET","/deploy/strategies","deploy::strategies"),("POST","/deploy/plan","deploy::plan")]
for m,p,f in routes:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("rolling worker: deploy strategies (rolling/blue-green/canary/A-B) + demo record/query")
    threading.Event().wait()
