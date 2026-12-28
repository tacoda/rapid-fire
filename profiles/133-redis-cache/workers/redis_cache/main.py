"""Redis via Docker — cache, pub-sub, rate limiting on a real Redis."""
import os, sys, threading, subprocess, time
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="redisw"))
CONTAINER="iii-redis-demo"
RC=["docker","exec",CONTAINER,"redis-cli"]
def _sh(c): return subprocess.run(c,capture_output=True,text=True,timeout=30)
def setup(payload):
    if _sh(["docker","container","inspect",CONTAINER]).returncode!=0:
        r=_sh(["docker","run","-d","--name",CONTAINER,"-p","56379:6379","redis:7"])
        if r.returncode!=0: return {"status_code":500,"body":{"error":r.stderr[:300]}}
        time.sleep(1)
    return {"status_code":200,"body":{"container":CONTAINER,"ping":_sh(RC+["PING"]).stdout.strip()}}
def get(payload):
    k=payload.get("body",{}).get("key","")
    r=_sh(RC+["GET",k])
    return {"status_code":200,"body":{"key":k,"value":r.stdout.strip() or None}}
def set(payload):
    b=payload.get("body",{})
    cmd=RC+["SET",b.get("key",""),str(b.get("value",""))]
    if b.get("ttl"): cmd+=["EX",str(b["ttl"])]
    r=_sh(cmd)
    return {"status_code":200,"body":{"result":r.stdout.strip()}}
def ratelimit(payload):
    b=payload.get("body",{})
    key="rl:"+b.get("key","anon"); limit=int(b.get("limit",5)); window=int(b.get("window",60))
    cur=int(_sh(RC+["INCR",key]).stdout.strip() or 0)
    if cur==1: _sh(RC+["EXPIRE",key,str(window)])
    return {"status_code":200,"body":{"allowed":cur<=limit,"count":cur,"limit":limit,"window":window}}
worker.register_function("redis::setup",setup)
worker.register_function("redis::get",get)
worker.register_function("redis::set",set)
worker.register_function("redis::ratelimit",ratelimit)
for m,p,f in [("POST","/redis/setup","redis::setup"),("POST","/redis/get","redis::get"),("POST","/redis/set","redis::set"),("POST","/redis/ratelimit","redis::ratelimit")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("redis worker: real redis via docker (port 56379)")
    threading.Event().wait()
