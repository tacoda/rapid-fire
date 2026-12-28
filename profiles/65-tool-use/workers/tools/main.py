"""Tool Use — LLM function calling pattern.

LLM outputs structured JSON specifying which function to call
and with what arguments. The worker validates and executes.

Functions:
  tools::define   — register available tools
  tools::execute  — execute a tool call from LLM output
  tools::list     — list available tools
  tools::chain    — chain multiple tool calls
"""
import os, sys, threading, json, uuid
from datetime import datetime, timezone
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="tools"))
def _s(fn,p): return worker.call({"function_id":fn,"payload":p})
SCOPE="tools:results"
TOOLS={
    "get_weather":{"description":"Get weather for a city","params":{"city":"string"}},
    "search_web":{"description":"Search the web","params":{"query":"string"}},
    "calculate":{"description":"Evaluate a math expression","params":{"expression":"string"}},
    "send_email":{"description":"Send an email","params":{"to":"string","subject":"string","body":"string"}},
}
def define(payload):
    return {"status_code":200,"body":{"tools":TOOLS}}
def execute(payload):
    body=payload.get("body",{})
    tool_name=body.get("tool","")
    args=body.get("arguments",{})
    if tool_name not in TOOLS:
        return {"status_code":400,"body":{"error":"unknown tool","available":list(TOOLS.keys())}}
    result_id=str(uuid.uuid4())[:8]
    # Simulate tool execution
    if tool_name=="get_weather":
        result={"city":args.get("city","unknown"),"temp":72,"condition":"sunny"}
    elif tool_name=="search_web":
        result={"query":args.get("query",""),"results":["result1","result2","result3"]}
    elif tool_name=="calculate":
        expr=args.get("expression","0")
        try:
            result={"expression":expr,"result":eval(expr)}  # In production: use safe eval
        except Exception:
            result={"expression":expr,"error":"invalid expression"}
    elif tool_name=="send_email":
        result={"to":args.get("to",""),"status":"queued"}
    else:
        result={"error":"not implemented"}
    entry={"id":result_id,"tool":tool_name,"arguments":args,"result":result,"executed_at":datetime.now(timezone.utc).isoformat()}
    _s("state::set",{"scope":SCOPE,"key":result_id,"value":entry})
    return {"status_code":200,"body":entry}
def list_tools(payload):
    return {"status_code":200,"body":{"tools":TOOLS}}
def chain(payload):
    body=payload.get("body",{})
    calls=body.get("calls",[])
    results=[]
    for call in calls:
        r=execute({"body":call})
        results.append(r.get("body",{}))
    return {"status_code":200,"body":{"results":results,"count":len(results)}}
worker.register_function("tools::define",define)
worker.register_function("tools::execute",execute)
worker.register_function("tools::list",list_tools)
worker.register_function("tools::chain",chain)
for m,p,f in [("GET","/tools/list","tools::list"),("POST","/tools/execute","tools::execute"),("POST","/tools/chain","tools::chain")]:
    o=worker.observe({"function_id":"http::on-request","args":{"method":m,"path":p}},f); o.ready(timeout=30)
if __name__=="__main__":
    print("tools worker: LLM function calling pattern"); threading.Event().wait()
