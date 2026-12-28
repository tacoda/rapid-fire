"""Secrets Management — secure storage and rotation.

Store secrets encrypted at rest. Support rotation without
downtime. Never log secret values.

Functions:
  secrets::store   — store an encrypted secret
  secrets::get     — retrieve a secret (audit logged)
  secrets::rotate  — rotate a secret
  secrets::delete  — delete a secret
"""
import os, sys, threading, json, uuid, hashlib, base64
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="secrets"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="secrets:vault"
AUDIT_SCOPE="secrets:audit"
MASTER_KEY=os.environ.get("SECRETS_MASTER_KEY","demo-master-key").encode()
def _encrypt(value):
    # Simple XOR encryption for demo — use proper crypto in production
    key_hash=hashlib.sha256(MASTER_KEY).digest()
    encrypted=bytes(a^b for a,b in zip(value.encode(),key_hash*10))
    return base64.b64encode(encrypted).decode()
def _decrypt(encrypted):
    key_hash=hashlib.sha256(MASTER_KEY).digest()
    data=base64.b64decode(encrypted)
    decrypted=bytes(a^b for a,b in zip(data,key_hash*10))
    return decrypted.decode()
def _audit(action,key):
    entry={"action":action,"key":key,"at":datetime.now(timezone.utc).isoformat(),"id":str(uuid.uuid4())[:8]}
    _s("state::set",{"scope":AUDIT_SCOPE,"key":entry["id"],"value":entry})
def store(payload):
    body=payload.get("body",{})
    key=body.get("key","")
    value=body.get("value","")
    if not key or not value:
        return {"status_code":400,"body":{"error":"key and value required"}}
    encrypted=_encrypt(value)
    _s("state::set",{"scope":SCOPE,"key":key,"value":{"encrypted":encrypted,"version":1,"updated_at":datetime.now(timezone.utc).isoformat()}})
    _audit("store",key)
    return {"status_code":201,"body":{"stored":key,"version":1}}
def get(payload):
    q=payload.get("query_params",{})
    key=q.get("key","")
    entry=_s("state::get",{"scope":SCOPE,"key":key})
    if entry is None:
        return {"status_code":404,"body":{"error":"not found"}}
    _audit("get",key)
    value=_decrypt(entry.get("encrypted",""))
    return {"status_code":200,"body":{"key":key,"value":value,"version":entry.get("version",1)}}
def rotate(payload):
    body=payload.get("body",{})
    key=body.get("key","")
    new_value=body.get("value","")
    entry=_s("state::get",{"scope":SCOPE,"key":key})
    if entry is None:
        return {"status_code":404,"body":{"error":"not found"}}
    version=entry.get("version",1)+1
    encrypted=_encrypt(new_value)
    _s("state::set",{"scope":SCOPE,"key":key,"value":{"encrypted":encrypted,"version":version,"updated_at":datetime.now(timezone.utc).isoformat()}})
    _audit("rotate",key)
    return {"status_code":200,"body":{"rotated":key,"version":version}}
def delete(payload):
    q=payload.get("query_params",{})
    key=q.get("key","")
    _s("state::delete",{"scope":SCOPE,"key":key})
    _audit("delete",key)
    return {"status_code":200,"body":{"deleted":key}}
worker.register_function("secrets::store",store)
worker.register_function("secrets::get",get)
worker.register_function("secrets::rotate",rotate)
worker.register_function("secrets::delete",delete)
for m,p,f in [("POST","/secrets/store","secrets::store"),("GET","/secrets/get","secrets::get"),("POST","/secrets/rotate","secrets::rotate"),("DELETE","/secrets/delete","secrets::delete")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("secrets worker: encrypted secrets management"); threading.Event().wait()
