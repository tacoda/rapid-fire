"""GitHub Integration — issues, PRs, webhooks."""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="github_int"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="github:data"
def create_issue(payload):
    body=payload.get("body",{})
    iid=str(uuid.uuid4())[:8]
    issue={"id":iid,"repo":body.get("repo",""),"title":body.get("title",""),"state":"open","at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":f"issue:{iid}","value":issue})
    return {"status_code":201,"body":issue}
def create_pr(payload):
    body=payload.get("body",{})
    pid=str(uuid.uuid4())[:8]
    pr={"id":pid,"repo":body.get("repo",""),"title":body.get("title",""),"head":body.get("head",""),"base":body.get("base","main"),"state":"open","at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":f"pr:{pid}","value":pr})
    return {"status_code":201,"body":pr}
def webhook(payload):
    body=payload.get("body",{})
    event=payload.get("headers",{}).get("x-github-event","unknown")
    _s("state::set",{"scope":SCOPE,"key":f"event:{uuid.uuid4()}","value":{"event":event,"action":body.get("action",""),"at":datetime.now(timezone.utc).isoformat()}})
    return {"status_code":200,"body":{"received":True}}
def list_items(payload):
    keys=_s("state::list_keys",{"scope":SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    items=[]
    for k in ks:
        v=_s("state::get",{"scope":SCOPE,"key":k})
        if v: items.append(v)
    return {"status_code":200,"body":{"items":items,"count":len(items)}}
worker.register_function("github_int::create_issue",create_issue)
worker.register_function("github_int::create_pr",create_pr)
worker.register_function("github_int::webhook",webhook)
worker.register_function("github_int::list",list_items)
for m,p,f in [("POST","/github/issue","github_int::create_issue"),("POST","/github/pr","github_int::create_pr"),("POST","/github/webhook","github_int::webhook"),("GET","/github/list","github_int::list")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("github_int worker: issues, PRs, webhooks"); threading.Event().wait()
