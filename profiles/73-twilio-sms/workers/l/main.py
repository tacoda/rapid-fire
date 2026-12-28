"""Twilio — SMS, voice, status callbacks."""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="twilio"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="twilio:messages"
def send_sms(payload):
    body=payload.get("body",{})
    mid=str(uuid.uuid4())[:8]
    entry={"id":mid,"to":body.get("to",""),"body":body.get("body",""),"type":"sms","status":"sent","at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":mid,"value":entry})
    return {"status_code":201,"body":entry}
def voice(payload):
    body=payload.get("body",{})
    mid=str(uuid.uuid4())[:8]
    entry={"id":mid,"to":body.get("to",""),"type":"voice","url":body.get("url",""),"status":"initiated","at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":mid,"value":entry})
    return {"status_code":201,"body":entry}
def status_callback(payload):
    body=payload.get("body",{})
    sid=body.get("MessageSid","")
    existing=_s("state::get",{"scope":SCOPE,"key":sid})
    if existing: existing["status"]=body.get("MessageStatus","unknown"); _s("state::set",{"scope":SCOPE,"key":sid,"value":existing})
    return {"status_code":200,"body":{"ok":True}}
worker.register_function("twilio::sms",send_sms)
worker.register_function("twilio::voice",voice)
worker.register_function("twilio::status",status_callback)
for m,p,f in [("POST","/twilio/sms","twilio::sms"),("POST","/twilio/voice","twilio::voice"),("POST","/twilio/status","twilio::status")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("twilio worker: SMS + voice"); threading.Event().wait()
