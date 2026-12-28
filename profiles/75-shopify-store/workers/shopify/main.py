"""Shopify Store — products, orders, webhooks."""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="shopify"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="shopify:data"
def create_product(payload):
    body=payload.get("body",{})
    pid=str(uuid.uuid4())[:8]
    p={"id":pid,"title":body.get("title",""),"price":body.get("price",0),"inventory":body.get("inventory",0),"at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":f"product:{pid}","value":p})
    return {"status_code":201,"body":p}
def create_order(payload):
    body=payload.get("body",{})
    oid=str(uuid.uuid4())[:8]
    o={"id":oid,"customer":body.get("customer",""),"items":body.get("items",[]),"total":body.get("total",0),"status":"pending","at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":f"order:{oid}","value":o})
    return {"status_code":201,"body":o}
def webhook(payload):
    body=payload.get("body",{})
    topic=payload.get("headers",{}).get("x-shopify-topic","unknown")
    _s("state::set",{"scope":SCOPE,"key":f"webhook:{uuid.uuid4()}","value":{"topic":topic,"at":datetime.now(timezone.utc).isoformat()}})
    return {"status_code":200,"body":{"received":True}}
worker.register_function("shopify::product",create_product)
worker.register_function("shopify::order",create_order)
worker.register_function("shopify::webhook",webhook)
for m,p,f in [("POST","/shopify/product","shopify::product"),("POST","/shopify/order","shopify::order"),("POST","/shopify/webhook","shopify::webhook")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("shopify worker: products, orders, webhooks"); threading.Event().wait()
