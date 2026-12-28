"""Slack Bot — slash commands, events, interactive messages."""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="slack"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="slack:messages"
def command(payload):
    body=payload.get("body",{})
    cmd=body.get("command","/help"); user=body.get("user_name","unknown")
    mid=str(uuid.uuid4())[:8]
    resp={"text":f"Command `{cmd}` from {user}","response_type":"in_channel"}
    _s("state::set",{"scope":SCOPE,"key":mid,"value":{"id":mid,"command":cmd,"user":user,"at":datetime.now(timezone.utc).isoformat()}})
    return {"status_code":200,"body":resp}
def event(payload):
    body=payload.get("body",{})
    return {"status_code":200,"body":{"ok":True,"event":body.get("type","unknown")}}
worker.register_function("slack::command",command)
worker.register_function("slack::event",event)
for m,p,f in [("POST","/slack/commands","slack::command"),("POST","/slack/events","slack::event")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("slack worker: commands + events"); threading.Event().wait()
