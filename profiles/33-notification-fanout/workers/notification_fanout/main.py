"""Notification fan-out via observers."""
import os, sys, threading, time
from iii import CallAction, InitOptions, register_worker
worker = register_worker(os.environ["III_URL"], InitOptions(worker_name="fanout"))

def on_notification(payload): return payload
worker.register_function("fanout::event", on_notification)

def make_channel(name):
    def handler(payload):
        data = payload.get("input", payload)
        print(f"[{name}] sending: {data.get('message', '')} to {data.get('user', '')}")
        worker.call({"function_id": "state::set", "payload": {"scope": "notifications", "key": f"{name}_{int(time.time()*1000)}", "value": {"channel": name, **data}}, "action": CallAction.Void()})
        return {"ok": True}
    return handler

for ch in ["email", "sms", "push", "slack"]:
    fid = f"fanout::ch_{ch}"
    worker.register_function(fid, make_channel(ch))
    _obs = worker.observe({"function_id": "fanout::event"}, fid)
    _obs.ready(timeout=30)

def notify(payload):
    worker.call({"function_id": "fanout::event", "payload": payload, "action": CallAction.Void()})
    return {"ok": True, "channels": 4}

worker.register_function("fanout::notify", notify)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("notification-fanout: 4 channels (email, sms, push, slack)")
    threading.Event().wait()
