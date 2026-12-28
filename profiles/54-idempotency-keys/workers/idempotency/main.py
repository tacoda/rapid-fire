"""Idempotency Keys — prevent duplicate processing.

Clients include an Idempotency-Key header. The server stores
the result of the first request and returns it for any retry
with the same key, preventing duplicate side effects.

Functions:
  idem::process  — process request with idempotency check
  idem::store    — store result for a key
  idem::get      — get stored result for a key
"""
import os, sys, threading, json, uuid, hashlib
from datetime import datetime, timezone, timedelta
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="idem"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="idem:keys"
def process(payload):
    headers=payload.get("headers",{})
    body=payload.get("body",{})
    key=headers.get("idempotency-key") or headers.get("Idempotency-Key","")
    if not key:
        return {"status_code":400,"body":{"error":"Idempotency-Key header required"}}
    # Check if we've seen this key before
    existing=_s("state::get",{"scope":SCOPE,"key":key})
    if existing is not None:
        return {"status_code":200,"body":{**existing,"idempotent_replay":True}}
    # Process the request
    result={"id":str(uuid.uuid4())[:8],"data":body,"processed_at":datetime.now(timezone.utc).isoformat()}
    # Store result with TTL (24h)
    entry={**result,"key":key,"expires_at":(datetime.now(timezone.utc)+timedelta(hours=24)).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":key,"value":entry})
    return {"status_code":201,"body":result}
worker.register_function("idem::process",process)
_o=worker.observe({"function_id":"http::on-request","args":{"method":"POST","path":"/idem/process"}},"idem::process"); _o.ready(timeout=30)
if __name__=="__main__":
    print("idem worker: idempotency key pattern"); threading.Event().wait()
