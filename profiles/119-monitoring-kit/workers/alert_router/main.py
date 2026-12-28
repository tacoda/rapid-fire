"""alert_router — part of the monitoring kit."""
import os, sys, threading, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="alert_router"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="kit:alert_router"
def collect(payload):
    body=payload.get("body",{})
    rid=str(uuid.uuid4())[:8]
    entry={"id":rid,"data":body,"at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":rid,"value":entry})
    return {"status_code":201,"body":entry}
worker.register_function("alert_router::collect",collect)
o=worker.observe({"function_id":"http::on-request","args":{"method":"POST","path":"/alert_router"}},"alert_router::collect"); o.ready(timeout=30)
if __name__=="__main__":
    print("alert_router: kit member ready")
    threading.Event().wait()
