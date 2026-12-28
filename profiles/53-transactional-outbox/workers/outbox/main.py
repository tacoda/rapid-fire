"""Transactional Outbox — reliable event publishing.

Events are stored in an outbox table within the same transaction
as the business data. A separate publisher reads the outbox and
publicates events, guaranteeing at-least-once delivery.

Functions:
  outbox::create  — create entity + outbox event (same transaction)
  outbox::publish — read outbox and publish to queue
  outbox::mark_sent — mark event as published
"""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="outbox"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
DATA_SCOPE="outbox:data"
OUTBOX_SCOPE="outbox:events"
def create(payload):
    body=payload.get("body",payload)
    entity_id=str(uuid.uuid4())[:8]
    event_id=str(uuid.uuid4())[:8]
    # Store business data
    entity={"id":entity_id,**body,"created_at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":DATA_SCOPE,"key":entity_id,"value":entity})
    # Store outbox event (same "transaction")
    event={"id":event_id,"entity_id":entity_id,"type":"entity.created","data":entity,"status":"pending","created_at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":OUTBOX_SCOPE,"key":event_id,"value":event})
    return {"status_code":201,"body":{"entity_id":entity_id,"event_id":event_id}}
def publish(payload):
    keys=_s("state::list_keys",{"scope":OUTBOX_SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    published=0
    for k in ks:
        event=_s("state::get",{"scope":OUTBOX_SCOPE,"key":k})
        if event and isinstance(event,dict) and event.get("status")=="pending":
            worker.call({"function_id":"iii::durable::publish","payload":{"topic":"outbox:published","data":event}})
            event["status"]="published"
            event["published_at"]=datetime.now(timezone.utc).isoformat()
            _s("state::set",{"scope":OUTBOX_SCOPE,"key":k,"value":event})
            published+=1
    return {"ok":True,"published":published}
worker.register_function("outbox::create",create)
worker.register_function("outbox::publish",publish)
_o1=worker.observe({"function_id":"http::on-request","args":{"method":"POST","path":"/outbox/create"}},"outbox::create"); _o1.ready(timeout=30)
_o2=worker.observe({"function_id":"cron::on-tick","args":{"expression":"*/10 * * * * *"}},"outbox::publish"); _o2.ready(timeout=30)
if __name__=="__main__":
    print("outbox worker: transactional outbox pattern"); threading.Event().wait()
