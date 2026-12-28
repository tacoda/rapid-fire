"""Polyglot platform — a holistic system with parts in different languages.

Demonstrates: build a complete system where each component uses the
language best suited to its problem domain, all coordinated through iii.

Architecture — best language for each job:
  ┌─────────────────────────────────────────────────────────┐
  │                    iii engine (bus)                      │
  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │
  │  │ Python   │ │TypeScript│ │  Rust    │ │   Go     │  │
  │  │ orchestr │ │  API     │ │ compute  │ │  infra   │  │
  │  │  ator    │ │  layer   │ │  engine  │ │  svcs    │  │
  │  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘  │
  │       └─────────────┴─────────────┴─────────────┘         │
  │                    state worker                          │
  └─────────────────────────────────────────────────────────┘

  Python  — orchestration, data processing, ML glue (this worker)
  TypeScript — web API, async I/O, real-time (profile 93)
  Rust    — performance-critical compute (profile 91)
  Go      — concurrent infrastructure services (profile 92)
  Shell   — system ops, Blood/Haskell via shell (profiles 95-96)
  Docker  — any other language/runtime (profile 97)
  FFI/C   — native code integration (profiles 98-99, 51)

Functions:
  poly::process     — Python data processing
  poly::route       — route a task to the right language worker
  poly::aggregate   — combine results from all language workers
  poly::languages   — list all supported languages and their roles
  poly::demo        — full polyglot demo
"""

import os
import sys
import threading
import json
from datetime import datetime, timezone

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="poly"),
)


def _state(fn, p):
    return worker.call({"function_id": fn, "payload": p})


# Each language mapped to its best-suited domain
LANGUAGES = {
    "python": {
        "sdk": "pip install iii-sdk",
        "best_for": "Orchestration, data processing, ML/AI, glue code",
        "profile": "This worker (45) + most profiles",
        "why": "Rich ecosystem, fast iteration, data libraries",
    },
    "typescript": {
        "sdk": "npm install iii",
        "best_for": "Web APIs, async I/O, real-time, frontend backends",
        "profile": "93-typescript-worker",
        "why": "Event loop model perfect for I/O-bound APIs",
    },
    "rust": {
        "sdk": "cargo add iii-sdk",
        "best_for": "Performance-critical compute, CLI tools, systems programming",
        "profile": "91-rust-worker, 98-ffi-rust",
        "why": "Zero-cost abstractions, memory safety, raw speed",
    },
    "go": {
        "sdk": "go get github.com/iii-engine/iii-sdk-go",
        "best_for": "Concurrent services, network servers, DevOps tools",
        "profile": "92-go-worker",
        "why": "Goroutines for massive concurrency, great stdlib",
    },
    "haskell": {
        "sdk": "via shell/compiled binary",
        "best_for": "Correctness-critical logic, formal verification, DSLs",
        "profile": "96-haskell-shell",
        "why": "Pure functions, strong type system, algebraic data types",
    },
    "blood": {
        "sdk": "via shell (esoteric)",
        "best_for": "Proof that ANY language works — esoteric included",
        "profile": "95-blood-shell",
        "why": "Demonstrates iii is unbounded: shell + WebSocket = worker",
    },
    "c/c++": {
        "sdk": "via FFI or C extension",
        "best_for": "Native libraries, hardware access, legacy integration",
        "profile": "99-c-extension-python, 98-ffi-rust, 51-object-storage",
        "why": "Direct hardware/memory access, existing C libraries",
    },
    "docker/any": {
        "sdk": "any Docker image with WebSocket support",
        "best_for": "Legacy apps, specialized runtimes, language isolation",
        "profile": "97-docker-worker",
        "why": "Container = any language, any dependencies, any runtime",
    },
    "cobol": {
        "sdk": "via shell (GnuCOBOL)",
        "best_for": "Legacy mainframe integration, batch processing",
        "profile": "101-cobol-worker",
        "why": "Proves iii is unbounded — even 1959 languages work",
    },
    "java/jvm": {
        "sdk": "JVM + WebSocket library (proves Kotlin, Scala, Clojure, Groovy too)",
        "best_for": "Enterprise systems, Android, big JVM ecosystems",
        "profile": "102-java-worker",
        "why": "One JVM worker = every JVM language on iii",
    },
    "elixir/beam": {
        "sdk": "BEAM VM + WebSocket (proves Erlang, Gleam, LFE too)",
        "best_for": "Fault-tolerant distributed systems, real-time (WhatsApp-scale)",
        "profile": "103-elixir-worker",
        "why": "Actor model maps perfectly to iii's worker model",
    },
    "c": {
        "sdk": "compiled binary + WebSocket, or FFI from any language",
        "best_for": "Systems programming, embedded, maximum performance",
        "profile": "109-c-worker, 98-ffi-rust, 99-c-extension-python",
        "why": "The foundation — everything else compiles to C eventually",
    },
    "ruby": {
        "sdk": "gem install iii-sdk-ruby, or shell/Docker",
        "best_for": "Web apps (Rails), automation, DSLs, dev tooling",
        "profile": "110-ruby-worker",
        "why": "Rich gem ecosystem, fast prototyping, Rails integration",
    },
}


def process(payload: dict) -> dict:
    """Python: data processing and orchestration."""
    data = payload.get("data", [])
    if not isinstance(data, list):
        data = [data]

    processed = [
        {"item": item, "length": len(str(item)), "upper": str(item).upper(),
         "processed_by": "python", "domain": "data_processing"}
        for item in data
    ]

    _state("state::set", {"scope": "polyglot", "key": "py_result", "value": processed})
    return {"language": "python", "domain": "orchestration", "count": len(processed), "results": processed}


def route(payload: dict) -> dict:
    """Route a task to the best language worker for the job."""
    body = payload.get("body", payload)
    task_type = body.get("task_type", "compute")
    data = body.get("data", {})

    # Map task type to best language
    routing = {
        "orchestration": "python",
        "data_processing": "python",
        "api_request": "typescript",
        "real_time": "typescript",
        "compute_heavy": "rust",
        "native_call": "rust (FFI)" if "c" in str(body) else "c extension",
        "concurrent_io": "go",
        "network_service": "go",
        "system_op": "shell",
        "correctness_critical": "haskell",
        "anything_else": "docker",
    }

    best = routing.get(task_type, "python")
    rid = f"{task_type}:{datetime.now(timezone.utc).isoformat()}"

    _state("state::set", {"scope": "polyglot", "key": f"route:{rid[:20]}",
                          "value": {"task_type": task_type, "routed_to": best, "data": data, "at": rid}})

    return {
        "task_type": task_type,
        "routed_to": best,
        "reason": LANGUAGES.get(best.split(" ")[0], {}).get("why", ""),
        "sdk": LANGUAGES.get(best.split(" ")[0], {}).get("sdk", ""),
    }


def aggregate(payload: dict) -> dict:
    """Combine results from all language workers via shared state."""
    results = {}
    for lang in ["py", "ts", "rs", "go", "sh", "hs", "c"]:
        val = _state("state::get", {"scope": "polyglot", "key": f"{lang}_result"})
        if val is not None:
            results[lang] = val

    return {
        "coordinator": "python",
        "results": results,
        "languages_reporting": list(results.keys()),
        "message": "Each language did what it's best at — coordinated through iii",
    }


def languages(payload: dict) -> dict:
    """List all supported languages, their SDKs, and best use cases."""
    return {"languages": LANGUAGES, "count": len(LANGUAGES),
            "message": "iii is language-agnostic — pick the best tool for each job"}


def demo(payload: dict) -> dict:
    """Full polyglot demo — simulate all language workers contributing."""
    body = payload.get("body", payload)
    data = body.get("data", ["hello", "world", "iii"])

    # Python processes
    py_result = process({"data": data})

    # Simulate other languages writing results to shared state
    _state("state::set", {"scope": "polyglot", "key": "ts_result",
                          "value": [{"item": d, "processed_by": "typescript", "domain": "api"} for d in data]})
    _state("state::set", {"scope": "polyglot", "key": "rs_result",
                          "value": [{"item": d, "processed_by": "rust", "domain": "compute"} for d in data]})
    _state("state::set", {"scope": "polyglot", "key": "go_result",
                          "value": [{"item": d, "processed_by": "go", "domain": "concurrent"} for d in data]})
    _state("state::set", {"scope": "polyglot", "key": "sh_result",
                          "value": [{"item": d, "processed_by": "shell", "domain": "system"} for d in data]})

    agg = aggregate({})

    return {
        "demo": "holistic polyglot system",
        "input": data,
        "python_result": py_result,
        "all_languages": agg,
        "message": "One system, multiple languages, each in its element — all on iii",
    }


worker.register_function("poly::process", process)
worker.register_function("poly::route", route)
worker.register_function("poly::aggregate", aggregate)
worker.register_function("poly::languages", languages)
def status(payload):
    return {"worker": "py_processor", "language": "python", "status": "ready",
            "functions": ["poly::process", "poly::route", "poly::aggregate", "poly::languages", "poly::demo", "poly::status"]}

worker.register_function("poly::demo", demo)
worker.register_function("poly::status", status)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("poly worker: holistic polyglot platform")
    print(f"  languages: {', '.join(LANGUAGES.keys())}")
    threading.Event().wait()
