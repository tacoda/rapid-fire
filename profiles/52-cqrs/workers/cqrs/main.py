"""CQRS — Command Query Responsibility Segregation.

Write model (commands) and read model (queries) are separate.
Commands change state; queries read from optimized read models.

Functions:
  cqrs::command  — execute a command (write)
  cqrs::query    — execute a query (read from read model)
  cqrs::project  — update read model from events (queue observer)
"""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="cqrs"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
WRITE_SCOPE="cqrs:write"
READ_SCOPE="cqrs:read"
def command(payload):
    body=payload.get("body",payload)
    cmd_id=str(uuid.uuid4())[:8]
    cmd={"id":cmd_id,"type":body.get("type","create"),"data":body.get("data",{}),"at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":WRITE_SCOPE,"key":cmd_id,"value":cmd})
    worker.call({"function_id":"iii::durable::publish","payload":{"topic":"cqrs:events","data":cmd}})
    return {"status_code":202,"body":{"command_id":cmd_id,"status":"accepted"}}
def query(payload):
    q=payload.get("query_params",{})
    keys=_s("state::list_keys",{"scope":READ_SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    items=[]
    for k in ks:
        v=_s("state::get",{"scope":READ_SCOPE,"key":k})
        if v: items.append(v)
    return {"status_code":200,"body":{"items":items,"count":len(items)}}
def project(event):
    cmd_id=event.get("id","")
    data=event.get("data",{})
    read_model={"id":cmd_id,"type":event.get("type",""),**data,"projected_at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":READ_SCOPE,"key":cmd_id,"value":read_model})
    return {"ok":True,"projected":cmd_id}
worker.register_function("cqrs::command",command)
worker.register_function("cqrs::query",query)
worker.register_function("cqrs::project",project)
_o1=worker.observe({"function_id":"http::on-request","args":{"method":"POST","path":"/cqrs/command"}},"cqrs::command"); _o1.ready(timeout=30)
_o2=worker.observe({"function_id":"http::on-request","args":{"method":"GET","path":"/cqrs/query"}},"cqrs::query"); _o2.ready(timeout=30)
_o3=worker.observe({"function_id":"queue::on-message","args":{"topic":"cqrs:events"}},"cqrs::project"); _o3.ready(timeout=30)
if __name__=="__main__":
    print("cqrs worker: command/query separation"); threading.Event().wait()
