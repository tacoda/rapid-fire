"""OAuth2/OIDC (mock provider) + CORS on the API layer."""
import os, sys, threading, uuid, time, json
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="oauth"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
TOK="oauth:tokens"
ALLOWED_ORIGINS=["https://app.example.com","http://localhost:3000"]
def _cors_headers(payload):
    req=payload.get("headers",{}) if isinstance(payload.get("headers"),dict) else {}
    origin=req.get("origin") or req.get("Origin") or ""
    h={"access-control-allow-origin": origin if origin in ALLOWED_ORIGINS else ALLOWED_ORIGINS[0],
       "access-control-allow-methods":"GET,POST,OPTIONS","access-control-allow-headers":"authorization,content-type"}
    return h
def preflight(payload):
    return {"status_code":204,"headers":_cors_headers(payload),"body":""}
def authorize(payload):
    q=payload.get("query_params",{})
    code="demo-code" if q.get("client_id")=="demo" else None
    return {"status_code":302,"headers":{"location":f"{q.get('redirect_uri','http://localhost/cb')}?code={code}"},"body":{"code":code}}
def token(payload):
    b=payload.get("body",{})
    if b.get("grant_type")=="authorization_code" and b.get("code")=="demo-code":
        t="tok_"+str(uuid.uuid4())[:12]
        _s("state::set",{"scope":TOK,"key":t,"value":{"client_id":b.get("client_id","demo"),"exp":time.time()+3600}})
        return {"status_code":200,"headers":_cors_headers(payload),"body":{"access_token":t,"token_type":"Bearer","expires_in":3600}}
    return {"status_code":400,"body":{"error":"invalid_grant"}}
def verify(payload):
    b=payload.get("body",{})
    t=b.get("token","")
    v=_s("state::get",{"scope":TOK,"key":t})
    ok=bool(v) and v.get("exp",0)>time.time()
    return {"status_code":200,"body":{"active":ok,"client_id":(v or {}).get("client_id")}}
def api_data(payload):
    req=payload.get("headers",{})
    auth=req.get("authorization") or req.get("Authorization") or ""
    t=auth.replace("Bearer ","")
    v=_s("state::get",{"scope":TOK,"key":t})
    if not (v and v.get("exp",0)>time.time()):
        return {"status_code":401,"headers":_cors_headers(payload),"body":{"error":"unauthorized"}}
    return {"status_code":200,"headers":_cors_headers(payload),"body":{"data":[1,2,3],"user":v.get("client_id")}}
worker.register_function("oauth::authorize",authorize)
worker.register_function("oauth::token",token)
worker.register_function("oauth::verify",verify)
worker.register_function("api::data",api_data)
worker.register_function("http::preflight",preflight)
for m,p,f in [("OPTIONS","/api/data","http::preflight"),("GET","/api/data","api::data"),
              ("GET","/oauth/authorize","oauth::authorize"),("POST","/oauth/token","oauth::token"),("POST","/oauth/verify","oauth::verify")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("oauth worker: oauth2 mock + cors + protected api")
    threading.Event().wait()
