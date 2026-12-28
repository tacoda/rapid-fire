"""Event-sourced bank account.

Events are appended to a stream. The balance is a projection built by
replaying events — never stored directly.

Demonstrates: iii-stream as event store + projection pattern.

Try:
  iii call bank::deposit  --json '{"account":"alice","amount":100}'
  iii call bank::deposit  --json '{"account":"alice","amount":50}'
  iii call bank::withdraw --json '{"account":"alice","amount":30}'
  iii call bank::balance  --json '{"account":"alice"}'   # → 120
  iii call bank::history  --json '{"account":"alice"}'   # → all events
"""

import os
import sys
import threading
import uuid
from datetime import datetime, timezone

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="bank"),
)

STREAM = "bank-events"


def _append_event(account: str, event_type: str, data: dict) -> dict:
    event = {
        "event_id": str(uuid.uuid4())[:8],
        "account": account,
        "type": event_type,
        "data": data,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    worker.trigger(
        function_id="stream::append",
        payload={"stream": STREAM, "item": event},
    )
    return event


def _replay(account: str) -> list[dict]:
    result = worker.trigger(
        function_id="stream::list",
        payload={"stream": STREAM},
    )
    items = result.get("items", [])
    return [i for i in items if i.get("account") == account]


def deposit(payload: dict) -> dict:
    account = payload.get("account", "default")
    amount = payload.get("amount", 0)
    if amount <= 0:
        return {"error": "amount must be positive"}
    event = _append_event(account, "deposit", {"amount": amount})
    return {"ok": True, "event": event}


def withdraw(payload: dict) -> dict:
    account = payload.get("account", "default")
    amount = payload.get("amount", 0)
    if amount <= 0:
        return {"error": "amount must be positive"}
    # Check balance before allowing withdrawal
    bal = balance({"account": account})
    if bal.get("balance", 0) < amount:
        return {"error": "insufficient funds", "balance": bal.get("balance", 0)}
    event = _append_event(account, "withdraw", {"amount": amount})
    return {"ok": True, "event": event}


def balance(payload: dict) -> dict:
    """Project the current balance by replaying all events."""
    account = payload.get("account", "default")
    events = _replay(account)
    bal = 0
    for e in events:
        if e["type"] == "deposit":
            bal += e["data"]["amount"]
        elif e["type"] == "withdraw":
            bal -= e["data"]["amount"]
    return {"account": account, "balance": bal, "event_count": len(events)}


def history(payload: dict) -> dict:
    account = payload.get("account", "default")
    events = _replay(account)
    return {"account": account, "events": events}


worker.register_function("bank::deposit", deposit)
worker.register_function("bank::withdraw", withdraw)
worker.register_function("bank::balance", balance)
worker.register_function("bank::history", history)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("bank worker: event-sourced accounts on stream 'bank-events'")
    threading.Event().wait()
