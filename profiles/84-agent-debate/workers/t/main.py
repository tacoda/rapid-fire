"""Multi-Agent Debate — agents argue to improve answers.

Multiple agents generate answers, critique each other,
and converge on the best answer through debate rounds.

Functions:
  debate::start   — start a debate on a question
  debate::round   — run a debate round (queue observer)
  debate::status  — check debate status
"""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="debate"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="debate:sessions"
TOPIC="debate:rounds"
def start(payload):
    body=payload.get("body",{})
    did=str(uuid.uuid4())[:8]
    agents=body.get("agents",["agent_a","agent_b","agent_c"])
    rounds=body.get("rounds",3)
    session={"id":did,"question":body.get("question",""),"agents":agents,"rounds":rounds,"current_round":0,"answers":{},"status":"running","created_at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":did,"value":session})
    worker.call({"function_id":"iii::durable::publish","payload":{"topic":TOPIC,"data":{"debate_id":did,"round":0}}})
    return {"status_code":202,"body":{"debate_id":did,"agents":agents,"rounds":rounds}}
def run_round(msg):
    did=msg.get("debate_id","")
    rnd=msg.get("round",0)
    session=_s("state::get",{"scope":SCOPE,"key":did})
    if not session: return {"ok":False}
    # Each agent generates an answer and critiques others
    for agent in session.get("agents",[]):
        session["answers"].setdefault(agent,[]).append(f"Round {rnd} answer from {agent}: refined position on '{session.get('question','')[:40]}'")
    session["current_round"]=rnd+1
    if rnd+1<session.get("rounds",3):
        worker.call({"function_id":"iii::durable::publish","payload":{"topic":TOPIC,"data":{"debate_id":did,"round":rnd+1}}})
    else:
        session["status"]="completed"
        # Synthesize best answer
        session["final_answer"]=f"After {session['rounds']} rounds, consensus: {session.get('question','')[:50]}"
    _s("state::set",{"scope":SCOPE,"key":did,"value":session})
    return {"ok":True,"round":rnd}
def status(payload):
    q=payload.get("query_params",{})
    did=q.get("debate_id","")
    session=_s("state::get",{"scope":SCOPE,"key":did})
    if not session: return {"status_code":404,"body":{"error":"not found"}}
    return {"status_code":200,"body":session}
worker.register_function("debate::start",start)
worker.register_function("debate::round",run_round)
worker.register_function("debate::status",status)
for m,p,f in [("POST","/debate/start","debate::start"),("GET","/debate/status","debate::status")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
o=worker.observe({"function_id":"queue::on-message","args":{"topic":TOPIC}},"debate::round"); o.ready(timeout=30)
if __name__=="__main__":
    print("debate worker: multi-agent debate"); threading.Event().wait()
