"""Saga-style workflow engine with compensation.

Demonstrates: queue (step coordination) + state (workflow state machine) +
compensation logic (undo completed steps on failure).

An order workflow:
  1. reserve_inventory  → compensate: release_inventory
  2. charge_payment     → compensate: refund_payment
  3. ship_order         → compensate: cancel_shipment

If any step fails, all completed steps are compensated in reverse order.

Try:
  # Happy path
  iii call workflow::start --json '{"order_id":"ord_1","amount":99,"item":"widget"}'

  # Failure path (amount > 1000 triggers a simulated payment failure)
  iii call workflow::start --json '{"order_id":"ord_2","amount":9999,"item":"widget"}'

  # Check workflow state:
  iii call state::get --json '{"scope":"workflows","key":"ord_1"}'
"""

import os
import sys
import threading
import time
from datetime import datetime, timezone

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="workflow"),
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _get_workflow(order_id: str) -> dict:
    result = worker.trigger(
        function_id="state::get",
        payload={"scope": "workflows", "key": order_id},
    )
    return result.get("value") or {}


def _set_workflow(order_id: str, wf: dict):
    wf["updated_at"] = _now()
    worker.trigger(
        function_id="state::set",
        payload={"scope": "workflows", "key": order_id, "value": wf},
        action="void",
    )


def _publish(topic: str, data: dict):
    worker.trigger(
        function_id="iii::durable::publish",
        payload={"queue": topic, "data": data},
        action="void",
    )


# ── workflow definition ─────────────────────────────────────────────────────

STEPS = ["reserve", "charge", "ship"]

COMPENSATIONS = {
    "reserve": "release",
    "charge": "refund",
    "ship": "cancel_shipment",
}


# ── entry point ─────────────────────────────────────────────────────────────


def start(payload: dict) -> dict:
    order_id = payload.get("order_id")
    if not order_id:
        return {"error": "order_id required"}

    wf = {
        "order_id": order_id,
        "amount": payload.get("amount", 0),
        "item": payload.get("item", "unknown"),
        "status": "running",
        "current_step": 0,
        "completed_steps": [],
        "history": [{"event": "started", "at": _now()}],
    }
    _set_workflow(order_id, wf)
    _publish("wf.step", {"order_id": order_id, "step": "reserve"})
    return {"ok": True, "order_id": order_id, "status": "running"}


# ── step executor ───────────────────────────────────────────────────────────


def execute_step(payload: dict) -> dict:
    data = payload.get("data", payload)
    order_id = data["order_id"]
    step = data["step"]
    wf = _get_workflow(order_id)

    if wf.get("status") != "running":
        return {"ok": False, "reason": "workflow not running"}

    print(f"[workflow] {order_id}: executing step '{step}'")
    wf["history"].append({"event": f"step:{step}:started", "at": _now()})

    # Simulate step execution
    success = _do_step(step, wf)

    if success:
        wf["completed_steps"].append(step)
        wf["history"].append({"event": f"step:{step}:completed", "at": _now()})

        # Advance to next step or finish
        idx = STEPS.index(step)
        if idx + 1 < len(STEPS):
            next_step = STEPS[idx + 1]
            wf["current_step"] = idx + 1
            _set_workflow(order_id, wf)
            _publish("wf.step", {"order_id": order_id, "step": next_step})
        else:
            wf["status"] = "completed"
            wf["history"].append({"event": "workflow:completed", "at": _now()})
            _set_workflow(order_id, wf)
            print(f"[workflow] {order_id}: COMPLETED")
    else:
        # Compensate: undo completed steps in reverse order
        wf["status"] = "compensating"
        wf["history"].append({"event": f"step:{step}:failed", "at": _now()})
        _set_workflow(order_id, wf)
        _compensate(order_id, wf)

    return {"ok": success, "step": step}


def _do_step(step: str, wf: dict) -> bool:
    """Simulate step execution. Returns True on success."""
    time.sleep(0.3)
    if step == "reserve":
        print(f"  reserved {wf['item']}")
        return True
    if step == "charge":
        # Simulate payment failure for large amounts
        if wf.get("amount", 0) > 1000:
            print(f"  payment FAILED (amount ${wf['amount']} exceeds limit)")
            return False
        print(f"  charged ${wf['amount']}")
        return True
    if step == "ship":
        print(f"  shipped {wf['item']}")
        return True
    return False


def _compensate(order_id: str, wf: dict):
    """Undo completed steps in reverse order."""
    completed = wf.get("completed_steps", [])
    print(f"[workflow] {order_id}: compensating {len(completed)} steps")

    for step in reversed(completed):
        comp = COMPENSATIONS.get(step)
        if comp:
            print(f"  compensating: {comp} (undo {step})")
            wf["history"].append({"event": f"compensate:{comp}", "at": _now()})
            time.sleep(0.2)

    wf["status"] = "failed"
    wf["history"].append({"event": "workflow:failed", "at": _now()})
    _set_workflow(order_id, wf)
    print(f"[workflow] {order_id}: FAILED (compensated)")


# ── status query ────────────────────────────────────────────────────────────


def status(payload: dict) -> dict:
    order_id = payload.get("order_id")
    wf = _get_workflow(order_id)
    if not wf:
        return {"error": "workflow not found"}
    return wf


# ── register ────────────────────────────────────────────────────────────────

worker.register_function("workflow::start", start)
worker.register_function("workflow::execute_step", execute_step)
worker.register_function("workflow::status", status)

worker.observe(
    {
        "function_id": "durable:subscriber",
        "args": {"queue": "wf.step", "max_retries": 1, "backoff_ms": 500},
    },
    "workflow::execute_step",
)


if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("workflow engine: saga pattern with compensation")
    print("  steps: reserve → charge → ship")
    print("  iii call workflow::start --json '{\"order_id\":\"ord_1\",\"amount\":99}'")
    threading.Event().wait()
