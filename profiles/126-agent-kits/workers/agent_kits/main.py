"""Agent Kits — Kits = workers + skills + profiles, installed as a team from the registry"""
import os, sys, threading
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="agent_kits"))
def info(payload):
    return {"status_code": 200, "body": {"product": "Agent Kits", "note": "see README for usage"}}
worker.register_function("agent_kits::info", info)
o = worker.observe({"function_id": "http::on-request", "args": {"method": "GET", "path": "/agent_kits"}}, "agent_kits::info")
o.ready(timeout=30)
if __name__ == "__main__":
    print("agent_kits: Agent Kits")
    threading.Event().wait()
