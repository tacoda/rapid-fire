"""iii Cloud Deploy — Deploy targets: local engine, self-hosted VPS, or iii cloud"""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="iiicloud"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="iiicloud:data"

def record(payload):
    body=payload.get("body",{})
    rid=str(uuid.uuid4())[:8]
    entry={"id":rid,"data":body,"at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":rid,"value":entry})
    return {"status_code":201,"body":entry}

def query(payload):
    q=payload.get("query_params",{})
    keys=_s("state::list_keys",{"scope":SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    items=[]
    for k in ks:
        v=_s("state::get",{"scope":SCOPE,"key":k})
        if v: items.append(v)
    return {"status_code":200,"body":{"items":items,"count":len(items)}}

def deploy_targets(payload):
    return {"status_code":200,"body":{"targets":[
        {"name":"local","engine_url":"ws://127.0.0.1:49134","how":"iii compose --up on this machine"},
        {"name":"vps-self-hosted","engine_url":"wss://vps.example.com","how":"install iii engine on the VPS, TLS reverse proxy, point engine.url at it, pass keys with --env"},
        {"name":"iii-cloud","engine_url":"managed","how":"iii login && iii deploy . (see profiles 121-124)"},
    ],"note":"same worker-compose.yaml; only engine.url and env keys change"}}

def selfhost_plan(payload):
    return {"status_code":200,"body":{"target":"VPS self-hosting","steps":[
        "Provision any VPS (Linux x86_64/arm64)",
        "Install the iii binary on the VPS and start the engine (iii engine)",
        "Put a TLS reverse proxy in front (Caddy/nginx) -> wss://vps.example.com",
        "Open firewall only for 443; keep 49134 internal",
        "On your machine set engine.url: wss://vps.example.com in worker-compose.yaml",
        "iii compose --up --env MISTRAL_API_KEY=$MISTRAL_API_KEY  (keys via flags, not files)",
        "One VPS per environment (dev/staging/prod); snapshot the state worker data dir for backups",
    ]}}

def cloud_plan(payload):
    return {"status_code":200,"body":{"target":"iii cloud","steps":[
        "iii login  (or III_TOKEN / OIDC in CI)  — profile 121",
        "iii build --publish  in CI to prebuild the environment",
        "iii deploy .  (folder or git commit)  — profile 122",
        "iii deploy --rollback  to last Ready deployment  — profile 123",
        "iii cloud env add staging --env MISTRAL_API_KEY=...  — profile 124",
    ]}}

worker.register_function("iiicloud::record",record)
worker.register_function("iiicloud::query",query)
worker.register_function("deploy::targets",deploy_targets)
worker.register_function("selfhost::plan",selfhost_plan)
worker.register_function("cloud::plan",cloud_plan)
routes=[("POST","/iiicloud/record","iiicloud::record"),("GET","/iiicloud/query","iiicloud::query"),
        ("GET","/deploy/targets","deploy::targets"),("GET","/selfhost/plan","selfhost::plan"),
        ("GET","/cloud/plan","cloud::plan")]
for m,p,f in routes:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("iiicloud worker: deploy targets (local / VPS self-hosted / iii cloud)")
    threading.Event().wait()
