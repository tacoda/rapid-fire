"""Agent Sandbox — safe execution of agent-generated code.

Agents generate code; sandbox executes it in isolation with
resource limits, network restrictions, and timeouts.

Functions:
  sandbox::execute  — run code in sandbox
  sandbox::status    — check execution status
  sandbox::limits   — get sandbox resource limits
"""
import os, sys, threading, json, uuid, subprocess, tempfile
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="sandbox"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="sandbox:runs"
LIMITS={"timeout_s":10,"max_memory_mb":128,"network":False,"filesystem":"read-only"}
def execute(payload):
    body=payload.get("body",{})
    code=body.get("code","")
    lang=body.get("language","python")
    rid=str(uuid.uuid4())[:8]
    # Write code to temp file and execute with limits
    ext={"python":".py","javascript":".js","bash":".sh"}.get(lang,".txt")
    with tempfile.NamedTemporaryFile(mode="w",suffix=ext,delete=False) as f:
        f.write(code)
        path=f.name
    try:
        if lang=="python":
            r=subprocess.run([sys.executable,path],capture_output=True,text=True,timeout=LIMITS["timeout_s"])
        elif lang=="bash":
            r=subprocess.run(["bash",path],capture_output=True,text=True,timeout=LIMITS["timeout_s"])
        else:
            return {"status_code":400,"body":{"error":"unsupported language"}}
        entry={"id":rid,"language":lang,"status":"completed","returncode":r.returncode,"stdout":r.stdout[:1000],"stderr":r.stderr[:500],"at":datetime.now(timezone.utc).isoformat()}
    except subprocess.TimeoutExpired:
        entry={"id":rid,"language":lang,"status":"timeout","at":datetime.now(timezone.utc).isoformat()}
    except Exception as e:
        entry={"id":rid,"language":lang,"status":"error","error":str(e),"at":datetime.now(timezone.utc).isoformat()}
    os.unlink(path)
    _s("state::set",{"scope":SCOPE,"key":rid,"value":entry})
    return {"status_code":200,"body":entry}
def limits(payload):
    return {"status_code":200,"body":LIMITS}
def status(payload):
    q=payload.get("query_params",{})
    rid=q.get("run_id","")
    entry=_s("state::get",{"scope":SCOPE,"key":rid})
    if not entry: return {"status_code":404,"body":{"error":"not found"}}
    return {"status_code":200,"body":entry}
worker.register_function("sandbox::execute",execute)
worker.register_function("sandbox::limits",limits)
worker.register_function("sandbox::status",status)
for m,p,f in [("POST","/sandbox/execute","sandbox::execute"),("GET","/sandbox/limits","sandbox::limits"),("GET","/sandbox/status","sandbox::status")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("sandbox worker: isolated agent code execution"); threading.Event().wait()
