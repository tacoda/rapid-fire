"""Agent evaluation harness: run prompts N times, score, track regressions.

Try:
  iii call evaluator::run --json '{
    "name": "math_basic",
    "prompt": "What is 15 * 7? Reply with just the number.",
    "runs": 5,
    "expected": "105"
  }'

  iii call evaluator::results --json '{"name":"math_basic"}'
"""
import os, sys, threading, uuid, json
from datetime import datetime, timezone
from iii import CallAction, InitOptions, register_worker

worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="evaluator"))

def _now(): return datetime.now(timezone.utc).isoformat()

def run_eval(payload: dict) -> dict:
    name = payload.get("name", "unnamed")
    prompt = payload.get("prompt", "")
    runs = payload.get("runs", 3)
    expected = payload.get("expected", "")
    eval_id = str(uuid.uuid4())[:8]
    print(f"[evaluator] running eval '{name}' x{runs}")
    results = []
    for i in range(runs):
        session_id = f"eval_{eval_id}_run_{i}"
        worker.call({"function_id": "harness::send", "payload": {
            "session_id": session_id, "message": prompt, "options": {"max_turns": 3},
        }, "action": CallAction.Void()})
        results.append({"run": i, "session_id": session_id, "status": "pending"})
    worker.call({"function_id": "state::set", "payload": {
        "scope": "evals", "key": f"{name}_{eval_id}",
        "value": {"eval_id": eval_id, "name": name, "prompt": prompt, "expected": expected,
                   "runs": runs, "results": results, "status": "running", "started_at": _now()},
    }, "action": CallAction.Void()})
    return {"ok": True, "eval_id": eval_id, "name": name, "runs": runs}

def score(payload: dict) -> dict:
    eval_key = payload.get("eval_key")
    run_idx = payload.get("run")
    score_val = payload.get("score")
    notes = payload.get("notes", "")
    result = worker.call({"function_id": "state::get", "payload": {"scope": "evals", "key": eval_key}})
    ev = result or {}
    if "results" in ev and run_idx < len(ev["results"]):
        ev["results"][run_idx]["score"] = score_val
        ev["results"][run_idx]["notes"] = notes
        ev["results"][run_idx]["status"] = "scored"
    scored = [r for r in ev.get("results", []) if r.get("status") == "scored"]
    if len(scored) == ev.get("runs", 0):
        ev["status"] = "complete"
        scores = [r["score"] for r in scored if "score" in r]
        ev["avg_score"] = sum(scores) / len(scores) if scores else 0
    worker.call({"function_id": "state::set", "payload": {"scope": "evals", "key": eval_key, "value": ev}, "action": CallAction.Void()})
    return {"ok": True}

def results(payload: dict) -> dict:
    name = payload.get("name")
    all_evals = worker.call({"function_id": "state::list", "payload": {"scope": "evals"}})
    # state::list returns a list directly
    evals_list = all_evals if isinstance(all_evals, list) else []
    matching = [v for v in evals_list if isinstance(v, dict) and name in str(v.get("name", ""))]
    return {"name": name, "evals": matching}

worker.register_function("evaluator::run", run_eval)
worker.register_function("evaluator::score", score)
worker.register_function("evaluator::results", results)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("evaluator worker: agent quality testing ready")
    threading.Event().wait()
