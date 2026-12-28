"""The smallest possible iii worker: one function, no dependencies."""

import os
import sys
import threading

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="echo"),
)


def hello(payload: dict) -> dict:
    name = payload.get("name", "world")
    return {"message": f"Hello, {name}!", "from": "echo worker"}


def add(payload: dict) -> dict:
    a = payload.get("a", 0)
    b = payload.get("b", 0)
    return {"result": a + b}


worker.register_function("echo::hello", hello)
worker.register_function("echo::add", add)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("echo worker: registered echo::hello, echo::add")
    threading.Event().wait()
