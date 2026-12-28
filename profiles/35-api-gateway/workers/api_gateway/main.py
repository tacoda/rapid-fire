"""API gateway with path-based routing."""
import os, sys, threading, time
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="gateway"))

def _state(fn, p): return worker.call({"function_id": fn, "payload": p})

# Mock backends
def users_backend(payload):
    data = payload.get("input", payload)
    uid = data.get("path_params", {}).get("id", "unknown")
    return {"status_code": 200, "body": {"service": "users", "id": uid, "name": f"User {uid}"}}

def orders_backend(payload):
    data = payload.get("input", payload)
    oid = data.get("path_params", {}).get("id", "unknown")
    return {"status_code": 200, "body": {"service": "orders", "id": oid, "total": 99.99}}

worker.register_function("gateway::users", users_backend)
worker.register_function("gateway::orders", orders_backend)

# Gateway routes
def route_users(payload):
    data = payload.get("input", payload)
    return worker.call({"function_id": "gateway::users", "payload": data})

def route_orders(payload):
    data = payload.get("input", payload)
    return worker.call({"function_id": "gateway::orders", "payload": data})

def route_dashboard(payload):
    data = payload.get("input", payload)
    uid = data.get("path_params", {}).get("id", "unknown")
    user = worker.call({"function_id": "gateway::users", "payload": {"input": {"path_params": {"id": uid}}}})
    orders = worker.call({"function_id": "gateway::orders", "payload": {"input": {"path_params": {"id": "latest"}}}})
    return {"status_code": 200, "body": {"user": user.get("body"), "orders": orders.get("body")}}

worker.register_function("gateway::route_users", route_users)
worker.register_function("gateway::route_orders", route_orders)
worker.register_function("gateway::route_dashboard", route_dashboard)

_obs = worker.observe({"function_id": "http::on-request", "args": {"method": "GET", "path": "/users/:id"}}, "gateway::route_users")
_obs.ready(timeout=30)
_obs = worker.observe({"function_id": "http::on-request", "args": {"method": "GET", "path": "/orders/:id"}}, "gateway::route_orders")
_obs.ready(timeout=30)
_obs = worker.observe({"function_id": "http::on-request", "args": {"method": "GET", "path": "/dashboard/:id"}}, "gateway::route_dashboard")
_obs.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("api-gateway: /users/:id, /orders/:id, /dashboard/:id")
    threading.Event().wait()
