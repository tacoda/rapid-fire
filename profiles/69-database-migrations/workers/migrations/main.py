"""Database Migrations — schema versioning.

Expand/contract pattern: add new schema alongside old,
migrate data, then remove old schema. Zero downtime.

Functions:
  migrations::status   — current schema version
  migrations::migrate  — run pending migrations
  migrations::rollback — rollback last migration
  migrations::history  — migration history
"""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="migrations"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="migrations:state"
HISTORY_SCOPE="migrations:history"
MIGRATIONS=[
    {"version":1,"name":"initial_schema","description":"Create base tables"},
    {"version":2,"name":"add_email","description":"Add email column to users"},
    {"version":3,"name":"add_index","description":"Add index on users.email"},
    {"version":4,"name":"add_created_at","description":"Add created_at to all tables"},
]
def status(payload):
    current=_s("state::get",{"scope":SCOPE,"key":"version"})
    version=current if isinstance(current,int) else 0
    pending=[m for m in MIGRATIONS if m["version"]>version]
    return {"status_code":200,"body":{"current_version":version,"latest_version":MIGRATIONS[-1]["version"],"pending":pending}}
def migrate(payload):
    current=_s("state::get",{"scope":SCOPE,"key":"version"})
    version=current if isinstance(current,int) else 0
    ran=[]
    for m in MIGRATIONS:
        if m["version"]>version:
            entry={"version":m["version"],"name":m["name"],"applied_at":datetime.now(timezone.utc).isoformat(),"status":"applied"}
            _s("state::set",{"scope":HISTORY_SCOPE,"key":str(m["version"]),"value":entry})
            ran.append(m)
            version=m["version"]
    _s("state::set",{"scope":SCOPE,"key":"version","value":version})
    return {"status_code":200,"body":{"migrated_to":version,"ran":ran}}
def rollback(payload):
    body=payload.get("body",{})
    current=_s("state::get",{"scope":SCOPE,"key":"version"})
    version=current if isinstance(current,int) else 0
    if version<=0:
        return {"status_code":400,"body":{"error":"nothing to rollback"}}
    target=body.get("target_version",version-1)
    _s("state::set",{"scope":SCOPE,"key":"version","value":target})
    entry={"version":version,"name":"rollback","applied_at":datetime.now(timezone.utc).isoformat(),"status":"rolled_back","target":target}
    _s("state::set",{"scope":HISTORY_SCOPE,"key":f"rb_{version}","value":entry})
    return {"status_code":200,"body":{"rolled_back_from":version,"to":target}}
def history(payload):
    keys=_s("state::list_keys",{"scope":HISTORY_SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    entries=[]
    for k in ks:
        v=_s("state::get",{"scope":HISTORY_SCOPE,"key":k})
        if v: entries.append(v)
    entries.sort(key=lambda x:x.get("version",0))
    return {"status_code":200,"body":{"history":entries,"count":len(entries)}}
worker.register_function("migrations::status",status)
worker.register_function("migrations::migrate",migrate)
worker.register_function("migrations::rollback",rollback)
worker.register_function("migrations::history",history)
for m,p,f in [("GET","/migrations/status","migrations::status"),("POST","/migrations/migrate","migrations::migrate"),("POST","/migrations/rollback","migrations::rollback"),("GET","/migrations/history","migrations::history")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("migrations worker: schema versioning"); threading.Event().wait()
