"""Long-Term Agent Memory — agents remember across sessions.

Store facts, preferences, and history. Retrieve relevant
memories when processing new tasks.

Functions:
  mem::store    — store a memory
  mem::recall   — retrieve relevant memories for a query
  mem::forget   — delete a memory
  mem::profile  — get user/agent profile
"""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="memory"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
MEM_SCOPE="mem:store"
PROFILE_SCOPE="mem:profiles"
def store(payload):
    body=payload.get("body",{})
    mid=str(uuid.uuid4())[:8]
    mem={"id":mid,"agent":body.get("agent","default"),"type":body.get("type","fact"),"content":body.get("content",""),"tags":body.get("tags",[]),"importance":body.get("importance",5),"created_at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":MEM_SCOPE,"key":mid,"value":mem})
    return {"status_code":201,"body":mem}
def recall(payload):
    body=payload.get("body",{})
    query=body.get("query","")
    agent=body.get("agent","default")
    keys=_s("state::list_keys",{"scope":MEM_SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    memories=[]
    for k in ks:
        v=_s("state::get",{"scope":MEM_SCOPE,"key":k})
        if v and isinstance(v,dict) and v.get("agent")==agent:
            content=str(v.get("content","")).lower()
            if any(word in content for word in query.lower().split()):
                memories.append(v)
    memories.sort(key=lambda x:x.get("importance",0),reverse=True)
    return {"status_code":200,"body":{"memories":memories[:10],"count":len(memories)}}
def profile(payload):
    q=payload.get("query_params",{})
    agent=q.get("agent","default")
    keys=_s("state::list_keys",{"scope":MEM_SCOPE})
    ks=keys.get("keys",[]) if isinstance(keys,dict) else []
    facts=[]; prefs=[]
    for k in ks:
        v=_s("state::get",{"scope":MEM_SCOPE,"key":k})
        if v and v.get("agent")==agent:
            if v.get("type")=="fact": facts.append(v)
            elif v.get("type")=="preference": prefs.append(v)
    return {"status_code":200,"body":{"agent":agent,"facts":facts,"preferences":prefs,"total_memories":len(facts)+len(prefs)}}
worker.register_function("mem::store",store)
worker.register_function("mem::recall",recall)
worker.register_function("mem::profile",profile)
for m,p,f in [("POST","/mem/store","mem::store"),("POST","/mem/recall","mem::recall"),("GET","/mem/profile","mem::profile")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("memory worker: long-term agent memory"); threading.Event().wait()
