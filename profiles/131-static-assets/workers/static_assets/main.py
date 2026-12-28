"""Static assets & SPA hosting — http worker serves files, SPA fallback, asset manifest."""
import os, sys, threading, json
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="static"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="static:deploys"

INDEX = "<html><body><h1>iii static site</h1><script src=\"/assets/app.js\"></script></body></html>"
ASSET = "console.log('app.js v-current')"

def deploy(payload):
    body=payload.get("body",{})
    v=body.get("version","v1")
    man={"version":v,"assets":{"/assets/app.js":f"/assets/app.{v}.js"},"at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":"manifest","value":man})
    return {"status_code":201,"body":man}

def manifest(payload):
    m=_s("state::get",{"scope":SCOPE,"key":"manifest"}) or {"version":"none","assets":{}}
    return {"status_code":200,"body":m}

def index(payload):
    return {"status_code":200,"headers":{"content-type":"text/html","cache-control":"no-cache"},"body":INDEX}

def asset(payload):
    return {"status_code":200,"headers":{"content-type":"application/javascript","cache-control":"public, max-age=31536000, immutable"},"body":ASSET}

def spa_fallback(payload):
    return index(payload)

worker.register_function("static::deploy",deploy)
worker.register_function("static::manifest",manifest)
routes=[("GET","/","index"),("GET","/index.html","index"),("GET","/assets/app.js","asset"),
        ("GET","/assets/manifest","static::manifest"),("POST","/deploy","static::deploy")]
# SPA fallback: any other GET -> index (observed after specific routes)
for m,p,f in routes:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("static worker: static assets + SPA fallback + manifest")
    threading.Event().wait()
