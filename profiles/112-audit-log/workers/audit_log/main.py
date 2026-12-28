"""Audit trail worker — a publishable custom iii worker.

Every action is recorded immutably with a hash chain, suitable for
SOX / GDPR / HIPAA audit requirements.

Functions:
  audit_log::record  — append an entry to the trail
  audit_log::query   — query entries by actor/resource/time
  audit_log::verify  — verify the hash chain integrity
  audit_log::export  — export the trail for compliance review

This worker is designed to be PUBLISHED to your team's registry:
  iii build --publish     # builds + publishes package://yourteam/audit-trail
  # Consumers then use:  worker: package://yourteam/audit-trail
"""

import os
import sys
import threading
import json
import uuid
import hashlib
from datetime import datetime, timezone

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="audit_log"),
)

SCOPE = "audit_log:trail"
CHAIN_SCOPE = "audit_log:chain"


def _s(fn, p):
    return worker.call({"function_id": fn, "payload": p})


def _hash(entry: dict, prev_hash: str) -> str:
    """Hash chain: each entry includes the previous hash."""
    data = json.dumps(entry, sort_keys=True) + prev_hash
    return hashlib.sha256(data.encode()).hexdigest()


def record(payload: dict) -> dict:
    """Append an immutable entry to the audit trail."""
    body = payload.get("body", payload)
    eid = str(uuid.uuid4())

    # Get previous hash for the chain
    prev = _s("state::get", {"scope": CHAIN_SCOPE, "key": "head"}) or ""

    entry = {
        "id": eid,
        "action": body.get("action", ""),
        "actor": body.get("actor", ""),
        "resource": body.get("resource", ""),
        "details": body.get("details", {}),
        "at": datetime.now(timezone.utc).isoformat(),
        "prev_hash": prev,
    }
    entry["hash"] = _hash(entry, prev)

    # Store entry and update chain head
    _s("state::set", {"scope": SCOPE, "key": eid, "value": entry})
    _s("state::set", {"scope": CHAIN_SCOPE, "key": "head", "value": entry["hash"]})

    return {"status_code": 201, "body": {"id": eid, "hash": entry["hash"][:16]}}


def query(payload: dict) -> dict:
    """Query audit entries with optional filters."""
    q = payload.get("query_params", {})
    actor = q.get("actor", "")
    resource = q.get("resource", "")

    keys = _s("state::list_keys", {"scope": SCOPE})
    ks = keys.get("keys", []) if isinstance(keys, dict) else []
    entries = []
    for k in ks:
        v = _s("state::get", {"scope": SCOPE, "key": k})
        if v and isinstance(v, dict):
            if actor and v.get("actor") != actor:
                continue
            if resource and v.get("resource") != resource:
                continue
            entries.append(v)
    entries.sort(key=lambda x: x.get("at", ""))
    return {"status_code": 200, "body": {"entries": entries, "count": len(entries)}}


def verify(payload: dict) -> dict:
    """Verify the hash chain integrity."""
    keys = _s("state::list_keys", {"scope": SCOPE})
    ks = keys.get("keys", []) if isinstance(keys, dict) else []
    entries = []
    for k in ks:
        v = _s("state::get", {"scope": SCOPE, "key": k})
        if v:
            entries.append(v)
    entries.sort(key=lambda x: x.get("at", ""))

    prev = ""
    for e in entries:
        expected = _hash({k: v for k, v in e.items() if k != "hash"}, prev)
        if e.get("hash") != expected:
            return {"status_code": 200, "body": {"valid": False, "broken_at": e.get("id")}}
        prev = e["hash"]
    return {"status_code": 200, "body": {"valid": True, "entries": len(entries)}}


def export(payload: dict) -> dict:
    """Export the full trail as JSON for compliance review."""
    r = query({"query_params": {}})
    return {"status_code": 200, "body": {"exported_at": datetime.now(timezone.utc).isoformat(), "entries": r["body"]["entries"]}}


worker.register_function("audit_log::record", record)
worker.register_function("audit_log::query", query)
worker.register_function("audit_log::verify", verify)
worker.register_function("audit_log::export", export)

for m, p, f in [
    ("POST", "/audit/record", "audit_log::record"),
    ("GET", "/audit/query", "audit_log::query"),
    ("GET", "/audit/verify", "audit_log::verify"),
    ("GET", "/audit/export", "audit_log::export"),
]:
    o = worker.observe(
        {"function_id": "http::on-request", "args": {"method": m, "path": p}}, f
    )
    o.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("audit worker: hash-chained immutable trail — ready to publish")
    threading.Event().wait()
