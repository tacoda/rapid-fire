"""Agent Guardrails — safety layers for production agents.

Input validation, output filtering, PII detection,
content moderation, and rate limiting before/after agent runs.

Functions:
  guard::check_input   — validate input before agent
  guard::check_output  — validate output after agent
  guard::detect_pii    — scan for PII
  guard::moderate      — content moderation
  guard::rate_limit     — per-user rate limiting
"""
import os, sys, threading, json, uuid, re, time
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="guard"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="guard:logs"
RATE_SCOPE="guard:rates"
PII_PATTERNS={"email":r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}","ssn":r"\d{3}-\d{2}-\d{4}","credit_card":r"\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}","phone":r"\+?1?\s?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}"}
BLOCKED_WORDS=["hack","exploit","bypass","malware"]
def check_input(payload):
    body=payload.get("body",{})
    text=str(body.get("input",""))
    issues=[]
    for name,pattern in PII_PATTERNS.items():
        if re.search(pattern,text): issues.append(f"PII detected: {name}")
    for word in BLOCKED_WORDS:
        if word in text.lower(): issues.append(f"Blocked term: {word}")
    if issues:
        _s("state::set",{"scope":SCOPE,"key":str(uuid.uuid4()),"value":{"type":"input_blocked","issues":issues,"at":datetime.now(timezone.utc).isoformat()}})
        return {"status_code":400,"body":{"allowed":False,"issues":issues}}
    return {"status_code":200,"body":{"allowed":True}}
def check_output(payload):
    body=payload.get("body",{})
    text=str(body.get("output",""))
    issues=[]
    for name,pattern in PII_PATTERNS.items():
        if re.search(pattern,text): issues.append(f"PII in output: {name}")
    if issues:
        return {"status_code":200,"body":{"allowed":False,"issues":issues,"action":"output_filtered"}}
    return {"status_code":200,"body":{"allowed":True}}
def rate_limit(payload):
    body=payload.get("body",{})
    user=body.get("user","anonymous")
    limit=body.get("limit",10)
    window=int(time.time()//60)  # 1-minute windows
    key=f"{user}:{window}"
    current=_s("state::get",{"scope":RATE_SCOPE,"key":key}) or 0
    if current>=limit:
        return {"status_code":429,"body":{"allowed":False,"error":"rate limit exceeded","limit":limit}}
    _s("state::set",{"scope":RATE_SCOPE,"key":key,"value":current+1})
    return {"status_code":200,"body":{"allowed":True,"remaining":limit-current-1}}
worker.register_function("guard::input",check_input)
worker.register_function("guard::output",check_output)
worker.register_function("guard::rate",rate_limit)
for m,p,f in [("POST","/guard/input","guard::input"),("POST","/guard/output","guard::output"),("POST","/guard/rate","guard::rate")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("guard worker: agent safety guardrails"); threading.Event().wait()
