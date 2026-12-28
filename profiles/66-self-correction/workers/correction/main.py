"""Self-Correction — agent reviews and improves its output.

After generating output, the agent critiques it against
criteria, identifies issues, and regenerates if needed.

Functions:
  correction::generate  — generate initial output
  correction::critique  — review output against criteria
  correction::improve   — regenerate based on critique
  correction::loop      — full generate-critique-improve loop
"""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="correction"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="correction:sessions"
def generate(payload):
    body=payload.get("body",{})
    prompt=body.get("prompt","")
    session_id=body.get("session_id") or str(uuid.uuid4())[:8]
    # Simulate generation (in production: call LLM)
    output=f"Generated response for: {prompt[:50]}..."
    session={"id":session_id,"prompt":prompt,"iterations":[{"output":output,"at":datetime.now(timezone.utc).isoformat()}]}
    _s("state::set",{"scope":SCOPE,"key":session_id,"value":session})
    return {"status_code":200,"body":{"session_id":session_id,"output":output,"iteration":1}}
def critique(payload):
    body=payload.get("body",{})
    session_id=body.get("session_id","")
    output=body.get("output","")
    session=_s("state::get",{"scope":SCOPE,"key":session_id})
    if not session:
        return {"status_code":404,"body":{"error":"session not found"}}
    # Simulate critique (in production: call LLM)
    issues=[]
    if len(output)<20:
        issues.append("Output too short")
    if "?" not in output and "!" not in output:
        issues.append("Missing engagement")
    score=max(0,10-len(issues)*3)
    critique_result={"issues":issues,"score":score,"passed":len(issues)==0,"critiqued_at":datetime.now(timezone.utc).isoformat()}
    session["critique"]=critique_result
    _s("state::set",{"scope":SCOPE,"key":session_id,"value":session})
    return {"status_code":200,"body":critique_result}
def improve(payload):
    body=payload.get("body",{})
    session_id=body.get("session_id","")
    session=_s("state::get",{"scope":SCOPE,"key":session_id})
    if not session:
        return {"status_code":404,"body":{"error":"session not found"}}
    critique_data=session.get("critique",{})
    if critique_data.get("passed"):
        return {"status_code":200,"body":{"message":"no improvement needed","output":session["iterations"][-1]["output"]}}
    # Simulate improvement
    prev_output=session["iterations"][-1]["output"]
    improved=prev_output+" [Improved with more detail and engagement!]"
    session["iterations"].append({"output":improved,"at":datetime.now(timezone.utc).isoformat()})
    _s("state::set",{"scope":SCOPE,"key":session_id,"value":session})
    return {"status_code":200,"body":{"session_id":session_id,"output":improved,"iteration":len(session["iterations"])}}
def loop(payload):
    body=payload.get("body",{})
    prompt=body.get("prompt","")
    max_iterations=body.get("max_iterations",3)
    # Generate
    g=generate({"body":{"prompt":prompt}})
    session_id=g["body"]["session_id"]
    for i in range(max_iterations):
        session=_s("state::get",{"scope":SCOPE,"key":session_id})
        output=session["iterations"][-1]["output"]
        # Critique
        c=critique({"body":{"session_id":session_id,"output":output}})
        if c["body"].get("passed"):
            return {"status_code":200,"body":{"session_id":session_id,"final_output":output,"iterations":i+1,"passed":True}}
        # Improve
        improve({"body":{"session_id":session_id}})
    session=_s("state::get",{"scope":SCOPE,"key":session_id})
    return {"status_code":200,"body":{"session_id":session_id,"final_output":session["iterations"][-1]["output"],"iterations":max_iterations,"passed":False}}
worker.register_function("correction::generate",generate)
worker.register_function("correction::critique",critique)
worker.register_function("correction::improve",improve)
worker.register_function("correction::loop",loop)
for m,p,f in [("POST","/correction/generate","correction::generate"),("POST","/correction/critique","correction::critique"),("POST","/correction/improve","correction::improve"),("POST","/correction/loop","correction::loop")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("correction worker: self-correction loop"); threading.Event().wait()
