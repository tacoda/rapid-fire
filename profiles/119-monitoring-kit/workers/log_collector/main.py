"""log_collector — part of the monitoring kit."""
import os, sys, threading, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="log_collector"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="kit:log_collector"
def collect(payload):
    body=payload.get("body",{})
    rid=str(uuid.uuid4())[:8]
    entry={"id":rid,"data":body,"at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":rid,"value":entry})
    return {"status_code":201,"body":entry}
worker.register_function("log_collector::collect",collect)
o=worker.observe({"function_id":"http::on-request","args":{"method":"POST","path":"/log_collector"}},"log_collector::collect"); o.ready(timeout=30)
if __name__=="__main__":
    print("log_collector: kit member ready")
    threading.Event().wait()
