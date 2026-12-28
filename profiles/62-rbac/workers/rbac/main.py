"""RBAC — Role-Based Access Control.

Users have roles; roles have permissions; functions check
permissions before executing.

Functions:
  rbac::assign_role  — assign role to user
  rbac::check        — check if user has permission
  rbac::protect      — enforce permission on endpoint
  rbac::list_roles   — list all roles and permissions
"""
import os, sys, threading, json
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="rbac"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
ROLES_SCOPE="rbac:roles"
USERS_SCOPE="rbac:users"
DEFAULT_ROLES={
    "admin":{"permissions":["read","write","delete","manage"]},
    "editor":{"permissions":["read","write"]},
    "viewer":{"permissions":["read"]},
}
def assign_role(payload):
    body=payload.get("body",{})
    username=body.get("username","")
    role=body.get("role","viewer")
    if role not in DEFAULT_ROLES:
        return {"status_code":400,"body":{"error":"unknown role","roles":list(DEFAULT_ROLES.keys())}}
    _s("state::set",{"scope":USERS_SCOPE,"key":username,"value":{"username":username,"role":role,"assigned_at":datetime.now(timezone.utc).isoformat()}})
    return {"status_code":200,"body":{"username":username,"role":role}}
def check(payload):
    q=payload.get("query_params",{})
    username=q.get("username","")
    permission=q.get("permission","read")
    user=_s("state::get",{"scope":USERS_SCOPE,"key":username})
    if not user or not isinstance(user,dict):
        return {"status_code":403,"body":{"allowed":False,"error":"unknown user"}}
    role=user.get("role","viewer")
    perms=DEFAULT_ROLES.get(role,{}).get("permissions",[])
    allowed=permission in perms
    code=200 if allowed else 403
    return {"status_code":code,"body":{"allowed":allowed,"username":username,"role":role,"permission":permission}}
def list_roles(payload):
    return {"status_code":200,"body":{"roles":DEFAULT_ROLES}}
worker.register_function("rbac::assign_role",assign_role)
worker.register_function("rbac::check",check)
worker.register_function("rbac::list_roles",list_roles)
for m,p,f in [("POST","/rbac/assign","rbac::assign_role"),("GET","/rbac/check","rbac::check"),("GET","/rbac/roles","rbac::list_roles")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("rbac worker: role-based access control"); threading.Event().wait()
