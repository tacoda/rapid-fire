"""CDN/edge caching — cache-aside at the edge, purge on deploy, HIT/MISS stats."""
import os, sys, threading, time
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="edge"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
CACHE="edge:cache"; STATS="edge:stats"
def _stats():
    return _s("state::get",{"scope":STATS,"key":"s"}) or {"hit":0,"miss":0}
def _bump(kind):
    st=_stats(); st[kind]=st.get(kind,0)+1
    _s("state::set",{"scope":STATS,"key":"s","value":st})
def serve(payload):
    path=payload.get("query_params",{}).get("path","/") or payload.get("body",{}).get("path","/")
    c=_s("state::get",{"scope":CACHE,"key":path})
    if c:
        _bump("hit")
        return {"status_code":200,"headers":{"x-cache":"HIT"},"body":{"path":path,"from":"edge","body":c.get("body")}}
    _bump("miss")
    body=f"origin content for {path} at {time.time()}"
    _s("state::set",{"scope":CACHE,"key":path,"value":{"body":body,"at":time.time()}})
    return {"status_code":200,"headers":{"x-cache":"MISS"},"body":{"path":path,"from":"origin","body":body}}
def purge(payload):
    path=payload.get("body",{}).get("path")
    if path: _s("state::del",{"scope":CACHE,"key":path})
    else:
        ks=_s("state::list_keys",{"scope":CACHE}); ks=ks.get("keys",[]) if isinstance(ks,dict) else []
        for k in ks: _s("state::del",{"scope":CACHE,"key":k})
    return {"status_code":200,"body":{"purged":path or "all"}}
def stats(payload):
    return {"status_code":200,"body":_stats()}
worker.register_function("edge::serve",serve)
worker.register_function("edge::purge",purge)
worker.register_function("edge::stats",stats)
for m,p,f in [("GET","/edge/page","edge::serve"),("POST","/edge/purge","edge::purge"),("GET","/edge/stats","edge::stats")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("edge worker: cdn cache-aside + purge + stats")
    threading.Event().wait()
