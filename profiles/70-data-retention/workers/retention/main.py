"""Data Retention — TTL, archival, and compliance cleanup.

Automatically expire old data, archive to cold storage,
and enforce retention policies for compliance.

Functions:
  retention::set_policy  — set retention policy for a scope
  retention::cleanup     — run cleanup (cron triggered)
  retention::archive     — archive old data
  retention::status      — check retention status
"""
import os, sys, threading, json, uuid, time
from datetime import datetime, timezone, timedelta
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="retention"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
POLICIES_SCOPE="retention:policies"
ARCHIVE_SCOPE="retention:archive"
def set_policy(payload):
    body=payload.get("body",{})
    scope=body.get("scope","default")
    ttl_days=body.get("ttl_days",30)
    archive=body.get("archive",True)
    policy={"scope":scope,"ttl_days":ttl_days,"archive":archive,"updated_at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":POLICIES_SCOPE,"key":scope,"value":policy})
    return {"status_code":200,"body":policy}
def cleanup(payload):
    keys=_s("state::list_keys",{"scope":POLICIES_SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    cleaned=[]
    for scope_key in ks:
        policy=_s("state::get",{"scope":POLICIES_SCOPE,"key":scope_key})
        if not policy or not isinstance(policy,dict):
            continue
        ttl_days=policy.get("ttl_days",30)
        cutoff=(datetime.now(timezone.utc)-timedelta(days=ttl_days)).isoformat()
        # List keys in the target scope
        data_keys=_s("state::list_keys",{"scope":scope_key})
        dks=data_keys.get("keys",[]) if isinstance(data_keys,dict) else []
        for dk in dks:
            entry=_s("state::get",{"scope":scope_key,"key":dk})
            if entry and isinstance(entry,dict):
                created=entry.get("created_at","")
                if created and created<cutoff:
                    if policy.get("archive"):
                        _s("state::set",{"scope":ARCHIVE_SCOPE,"key":f"{scope_key}/{dk}","value":entry})
                    _s("state::delete",{"scope":scope_key,"key":dk})
                    cleaned.append(f"{scope_key}/{dk}")
    return {"ok":True,"cleaned":cleaned,"count":len(cleaned)}
def archive(payload):
    q=payload.get("query_params",{})
    keys=_s("state::list_keys",{"scope":ARCHIVE_SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    items=[]
    for k in ks:
        v=_s("state::get",{"scope":ARCHIVE_SCOPE,"key":k})
        if v: items.append({"key":k,"data":v})
    return {"status_code":200,"body":{"archived":items,"count":len(items)}}
def status(payload):
    keys=_s("state::list_keys",{"scope":POLICIES_SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    policies=[]
    for k in ks:
        v=_s("state::get",{"scope":POLICIES_SCOPE,"key":k})
        if v: policies.append(v)
    return {"status_code":200,"body":{"policies":policies,"count":len(policies)}}
worker.register_function("retention::set_policy",set_policy)
worker.register_function("retention::cleanup",cleanup)
worker.register_function("retention::archive",archive)
worker.register_function("retention::status",status)
for m,p,f in [("POST","/retention/policy","retention::set_policy"),("POST","/retention/cleanup","retention::cleanup"),("GET","/retention/archive","retention::archive"),("GET","/retention/status","retention::status")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
_o=worker.observe({"function_id":"cron::on-tick","args":{"expression":"0 0 * * *"}},"retention::cleanup"); _o.ready(timeout=30)
if __name__=="__main__":
    print("retention worker: TTL, archival, compliance cleanup"); threading.Event().wait()
