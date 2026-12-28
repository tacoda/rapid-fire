"""Stripe Payments — charges, refunds, webhooks."""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="stripe"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="stripe:payments"
def create_payment(payload):
    body=payload.get("body",{})
    pid=str(uuid.uuid4())[:8]
    p={"id":pid,"amount":body.get("amount",100),"currency":body.get("currency","usd"),"status":"pending","created_at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":pid,"value":p})
    return {"status_code":201,"body":p}
def webhook(payload):
    body=payload.get("body",{})
    eid=body.get("id",str(uuid.uuid4())[:8])
    _s("state::set",{"scope":SCOPE,"key":f"event:{eid}","value":{"id":eid,"type":body.get("type","unknown"),"at":datetime.now(timezone.utc).isoformat()}})
    obj=body.get("data",{}).get("object",{})
    if obj.get("id"):
        existing=_s("state::get",{"scope":SCOPE,"key":obj["id"]})
        if existing: existing["status"]=obj.get("status","pending"); _s("state::set",{"scope":SCOPE,"key":obj["id"],"value":existing})
    return {"status_code":200,"body":{"received":True}}
def get_payment(payload):
    q=payload.get("query_params",{}); pid=q.get("id","")
    p=_s("state::get",{"scope":SCOPE,"key":pid})
    if p is None: return {"status_code":404,"body":{"error":"not found"}}
    return {"status_code":200,"body":p}
worker.register_function("stripe::create_payment",create_payment)
worker.register_function("stripe::webhook",webhook)
worker.register_function("stripe::get_payment",get_payment)
for m,p,f in [("POST","/stripe/payment","stripe::create_payment"),("POST","/stripe/webhook","stripe::webhook"),("GET","/stripe/payment","stripe::get_payment")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("stripe worker: payments + webhooks"); threading.Event().wait()
