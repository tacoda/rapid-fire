"""Postgres via Docker — start the container, run SQL over the wire."""
import os, sys, threading, subprocess, json
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="pg"))

CONTAINER = "iii-pg-demo"
PG = ["docker","exec",CONTAINER,"psql","-U","postgres","-t","-A","-c"]

def _sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=60)

def setup(payload):
    r = _sh(["docker","container","inspect",CONTAINER])
    if r.returncode != 0:
        r = _sh(["docker","run","-d","--name",CONTAINER,"-e","POSTGRES_PASSWORD=postgres","-p","55432:5432","postgres:16"])
        if r.returncode != 0:
            return {"status_code":500,"body":{"error":"docker run failed","detail":r.stderr[:300]}}
        import time; time.sleep(3)
    sql = "CREATE TABLE IF NOT EXISTS users(id serial primary key, name text, created_at timestamptz default now())"
    r = _sh(PG+[sql])
    return {"status_code":200,"body":{"container":CONTAINER,"migration":r.stdout.strip() or "ok","err":r.stderr.strip()[:200]}}

def query(payload):
    body=payload.get("body",{})
    sql=body.get("sql","SELECT 1")
    r=_sh(PG+[sql])
    return {"status_code":200 if r.returncode==0 else 500,"body":{"sql":sql,"out":r.stdout.strip(),"err":r.stderr.strip()[:300]}}

worker.register_function("pg::setup",setup)
worker.register_function("pg::query",query)
o=worker.observe({"function_id":"http::on-request","args":{"method":"POST","path":"/pg/query"}},"pg::query"); o.ready(timeout=30)
o=worker.observe({"function_id":"http::on-request","args":{"method":"POST","path":"/pg/setup"}},"pg::setup"); o.ready(timeout=30)
if __name__=="__main__":
    print("pg worker: postgres via docker (port 55432)")
    threading.Event().wait()
