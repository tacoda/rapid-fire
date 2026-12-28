"""Polyglot coordinator — demonstrates iii's language-agnostic architecture.

iii workers communicate via WebSocket + JSON. Any language that can speak
WebSocket can be a iii worker. This coordinator shows the polyglot pattern:

  Python  — data processing, orchestration (full SDK: iii-sdk)
  Node/TS — API layer, async I/O (SDK: iii npm package or raw WebSocket)
  Rust    — performance-critical compute (SDK: iii-sdk crate)
  Go      — concurrent services (SDK: iii-sdk Go module)
  Shell   — system operations (iii CLI or raw WebSocket)
  Docker  — any language/runtime (container exposes WebSocket endpoint)

Functions:
  poly::process     — process data (Python)
  poly::aggregate   — aggregate results from all language workers
  poly::languages   — list supported languages and their SDKs
  poly::status      — return coordinator status
  poly::demo        — run a full polyglot demo
"""

import os
import sys
import threading
import json
import subprocess
from datetime import datetime, timezone

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="poly"),
)


def _state(function_id: str, payload: dict) -> dict:
    return worker.call({"function_id": function_id, "payload": payload})


LANGUAGES = {
    "python": {
        "sdk": "iii-sdk (pip install iii-sdk)",
        "best_for": "Data processing, orchestration, glue code, ML/AI",
        "example": "This worker",
    },
    "typescript": {
        "sdk": "iii (npm install iii) or raw WebSocket",
        "best_for": "API layer, async I/O, web handlers, real-time",
        "example": "workers/ts_api/main.js",
    },
    "rust": {
        "sdk": "iii-sdk (cargo add iii-sdk)",
        "best_for": "Performance-critical compute, CLI tools, systems",
        "example": "workers/rs_compute/",
    },
    "go": {
        "sdk": "iii-sdk (go get github.com/iii-engine/iii-sdk-go)",
        "best_for": "Concurrent services, network servers, DevOps",
        "example": "workers/go_worker/",
    },
    "shell": {
        "sdk": "iii CLI or raw WebSocket",
        "best_for": "System operations, file management, glue scripts",
        "example": "workers/sh_system/main.sh",
    },
    "docker": {
        "sdk": "Any — container exposes WebSocket endpoint",
        "best_for": "Legacy apps, specialized runtimes, isolation",
        "example": "Any Docker image with a iii-compatible endpoint",
    },
}


def process(payload: dict) -> dict:
    """Process data using Python (the coordinator's native language)."""
    data = payload.get("data", [])
    if not isinstance(data, list):
        data = [data]

    processed = [
        {
            "item": item,
            "length": len(str(item)),
            "upper": str(item).upper(),
            "processed_by": "python",
        }
        for item in data
    ]

    _state("state::set", {
        "scope": "polyglot",
        "key": "py_result",
        "value": processed,
    })

    return {
        "language": "python",
        "count": len(processed),
        "results": processed,
    }


def aggregate(payload: dict) -> dict:
    """Aggregate results from all polyglot workers via state."""
    results = {}
    for lang in ["py", "ts", "rs", "go", "sh"]:
        val = _state("state::get", {"scope": "polyglot", "key": f"{lang}_result"})
        if val is not None:
            results[lang] = val

    return {
        "coordinator": "python",
        "results": results,
        "languages_reporting": list(results.keys()),
        "total_workers": len(results),
    }


def languages(payload: dict) -> dict:
    """List all supported languages and their iii SDKs."""
    return {
        "languages": LANGUAGES,
        "count": len(LANGUAGES),
        "message": "iii is language-agnostic — any language with WebSocket support can be a worker",
    }


def status(payload: dict) -> dict:
    return {
        "coordinator": "python",
        "status": "healthy",
        "languages_supported": list(LANGUAGES.keys()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def demo(payload: dict) -> dict:
    """Run a full polyglot demo — process data and aggregate results."""
    data = payload.get("data", ["hello", "world", "iii"])

    # Step 1: Python processes the data
    py_result = process({"data": data})

    # Step 2: Simulate other language workers writing to state
    # (In production, these would be separate workers in Node/Rust/Go/Shell)
    _state("state::set", {
        "scope": "polyglot",
        "key": "ts_result",
        "value": [{"item": d, "processed_by": "typescript", "async": True} for d in data],
    })
    _state("state::set", {
        "scope": "polyglot",
        "key": "rs_result",
        "value": [{"item": d, "processed_by": "rust", "fast": True} for d in data],
    })
    _state("state::set", {
        "scope": "polyglot",
        "key": "sh_result",
        "value": [{"item": d, "processed_by": "shell", "system": True} for d in data],
    })

    # Step 3: Aggregate all results
    agg_result = aggregate({})

    return {
        "demo": "polyglot",
        "input": data,
        "python_result": py_result,
        "aggregated": agg_result,
        "message": "Each language did what it's best at, coordinated through iii state",
    }


worker.register_function("poly::process", process)
worker.register_function("poly::aggregate", aggregate)
worker.register_function("poly::languages", languages)
worker.register_function("poly::status", status)
worker.register_function("poly::demo", demo)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("poly worker: polyglot coordinator (Python)")
    print(f"  supports: {', '.join(LANGUAGES.keys())}")
    threading.Event().wait()
