"""Authentication — API key and JWT validation.

Validates credentials on HTTP endpoints before routing to handlers.
Supports API keys (simple) and JWT tokens (stateless).

Functions:
  auth::validate_key  — validate API key
  auth::validate_jwt  — validate JWT token
  auth::login         — issue token on valid credentials
  auth::protect       — middleware-style auth check
"""
import os, sys, threading, json, uuid, hashlib, hmac, base64
from datetime import datetime, timezone, timedelta
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="auth"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
KEYS_SCOPE="auth:keys"
USERS_SCOPE="auth:users"
SECRET=os.environ.get("JWT_SECRET","demo-secret-change-in-production")
def _hash_key(key): return hashlib.sha256(key.encode()).hexdigest()
def validate_key(payload):
    headers=payload.get("headers",{})
    key=headers.get("x-api-key") or headers.get("authorization","").replace("Bearer ","")
    if not key:
        return {"status_code":401,"body":{"error":"API key required"}}
    stored=_s("state::get",{"scope":KEYS_SCOPE,"key":_hash_key(key)})
    if stored is None:
        return {"status_code":401,"body":{"error":"invalid API key"}}
    return {"status_code":200,"body":{"valid":True,"client":stored.get("client","unknown")}}
def validate_jwt(payload):
    headers=payload.get("headers",{})
    token=headers.get("authorization","").replace("Bearer ","")
    if not token:
        return {"status_code":401,"body":{"error":"token required"}}
    try:
        parts=token.split(".")
        if len(parts)!=3:
            return {"status_code":401,"body":{"error":"invalid token format"}}
        payload_b64=parts[1]
        payload_b64+="="*(4-len(payload_b64)%4)
        data=json.loads(base64.urlsafe_b64decode(payload_b64))
        exp=data.get("exp",0)
        if datetime.now(timezone.utc).timestamp()>exp:
            return {"status_code":401,"body":{"error":"token expired"}}
        return {"status_code":200,"body":{"valid":True,"sub":data.get("sub"),"exp":exp}}
    except Exception as e:
        return {"status_code":401,"body":{"error":str(e)}}
def login(payload):
    body=payload.get("body",{})
    username=body.get("username","")
    password=body.get("password","")
    stored=_s("state::get",{"scope":USERS_SCOPE,"key":username})
    if not stored or stored.get("password_hash")!=_hash_key(password):
        return {"status_code":401,"body":{"error":"invalid credentials"}}
    exp=datetime.now(timezone.utc)+timedelta(hours=24)
    token_payload={"sub":username,"exp":int(exp.timestamp()),"iat":int(datetime.now(timezone.utc).timestamp())}
    token_b64=base64.urlsafe_b64encode(json.dumps(token_payload).encode()).decode().rstrip("=")
    sig=hmac.new(SECRET.encode(),token_b64.encode(),hashlib.sha256).hexdigest()[:32]
    token=f"header.{token_b64}.{sig}"
    return {"status_code":200,"body":{"token":token,"expires_at":exp.isoformat()}}
def register(payload):
    body=payload.get("body",{})
    username=body.get("username","")
    password=body.get("password","")
    if not username or not password:
        return {"status_code":400,"body":{"error":"username and password required"}}
    _s("state::set",{"scope":USERS_SCOPE,"key":username,"value":{"username":username,"password_hash":_hash_key(password),"created_at":datetime.now(timezone.utc).isoformat()}})
    api_key=str(uuid.uuid4())
    _s("state::set",{"scope":KEYS_SCOPE,"key":_hash_key(api_key),"value":{"client":username,"created_at":datetime.now(timezone.utc).isoformat()}})
    return {"status_code":201,"body":{"username":username,"api_key":api_key}}
worker.register_function("auth::validate_key",validate_key)
worker.register_function("auth::validate_jwt",validate_jwt)
worker.register_function("auth::login",login)
worker.register_function("auth::register",register)
for m,p,f in [("POST","/auth/login","auth::login"),("POST","/auth/register","auth::register"),("GET","/auth/validate-key","auth::validate_key"),("GET","/auth/validate-jwt","auth::validate_jwt")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("auth worker: API key + JWT authentication"); threading.Event().wait()
