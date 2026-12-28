"""Bi-directional data sync via state observers."""
import os, sys, threading, time
from iii import InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="sync"))

def _state(fn, p): return worker.call({"function_id": fn, "payload": p})

SYNCING = set()

def make_sync_handler(src_scope, dst_scope):
    def handler(payload):
        data = payload.get("input", payload)
        key = data.get("key", "")
        if not key or key in SYNCING:
            return {"ok": True}
        SYNCING.add(key)
        try:
            new_value = data.get("new_value")
            if new_value is not None:
                new_value = {**new_value, "_synced_from": src_scope, "_synced_at": time.time()}
                _state("state::set", {"scope": dst_scope, "key": key, "value": new_value})
                print(f"[sync] {src_scope}->{dst_scope}: {key}")
        finally:
            SYNCING.discard(key)
        return {"ok": True}
    return handler

worker.register_function("sync::a_to_b", make_sync_handler("scope_a", "scope_b"))
worker.register_function("sync::b_to_a", make_sync_handler("scope_b", "scope_a"))
_obs = worker.observe({"function_id": "state::on-changed", "args": {"scope": "scope_a"}}, "sync::a_to_b")
_obs.ready(timeout=30)
_obs = worker.observe({"function_id": "state::on-changed", "args": {"scope": "scope_b"}}, "sync::b_to_a")
_obs.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("data-sync: scope_a <-> scope_b")
    threading.Event().wait()
