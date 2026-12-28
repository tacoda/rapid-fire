"""Multi-agent supervisor: one agent spawns sub-agents via harness::spawn.

Demonstrates: harness::spawn for fan-out/fan-in agentic workflows.
The supervisor decomposes a task, spawns sub-agents in parallel, and
collects their results.

Try:
  iii call coordinator::research --json '{
    "topic": "iii process communication engine",
    "aspects": ["architecture", "use cases", "comparison to alternatives"]
  }'

The supervisor will spawn one sub-agent per aspect, each researching
independently, then synthesize the findings.
"""

import os
import sys
import threading
import uuid

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="coordinator"),
)


def research(payload: dict) -> dict:
    """Supervisor: decompose a topic, spawn sub-agents, collect results."""
    topic = payload.get("topic", "")
    aspects = payload.get("aspects", ["overview"])
    research_id = str(uuid.uuid4())[:8]

    print(f"[coordinator] research '{topic}' — spawning {len(aspects)} sub-agents")

    # Store the research job
    worker.trigger(
        function_id="state::set",
        payload={
            "scope": "research",
            "key": research_id,
            "value": {
                "topic": topic,
                "aspects": aspects,
                "status": "in_progress",
                "results": {},
            },
        },
        action="void",
    )

    # Spawn a sub-agent for each aspect
    for aspect in aspects:
        child_session = f"research_{research_id}_{aspect.replace(' ', '_')}"
        print(f"[coordinator] spawning sub-agent for: {aspect}")

        worker.trigger(
            function_id="harness::send",
            payload={
                "session_id": child_session,
                "message": (
                    f"Research the following aspect of '{topic}': {aspect}\n"
                    "Be thorough but concise. Store your findings using "
                    f"coordinator::report with research_id='{research_id}' "
                    f"and aspect='{aspect}'."
                ),
                "options": {
                    "functions": {"allow": ["coordinator::report", "shell::fs::*"]},
                    "max_turns": 10,
                },
            },
            action="void",
        )

    return {
        "ok": True,
        "research_id": research_id,
        "sub_agents_spawned": len(aspects),
        "aspects": aspects,
    }


def report(payload: dict) -> dict:
    """Sub-agent callable: report findings back to the supervisor."""
    research_id = payload.get("research_id")
    aspect = payload.get("aspect")
    findings = payload.get("findings", "")

    print(f"[coordinator] received report for '{aspect}' (research {research_id})")

    # Store the sub-agent's findings
    result = worker.trigger(
        function_id="state::get",
        payload={"scope": "research", "key": research_id},
    )
    job = result.get("value") or {}
    job.setdefault("results", {})[aspect] = findings

    # Check if all aspects are done
    expected = set(job.get("aspects", []))
    received = set(job.get("results", {}).keys())
    if expected == received:
        job["status"] = "complete"
        print(f"[coordinator] research {research_id} COMPLETE")

    worker.trigger(
        function_id="state::set",
        payload={"scope": "research", "key": research_id, "value": job},
        action="void",
    )

    return {"ok": True, "aspect": aspect}


def results(payload: dict) -> dict:
    """Get the results of a research job."""
    research_id = payload.get("research_id")
    result = worker.trigger(
        function_id="state::get",
        payload={"scope": "research", "key": research_id},
    )
    return result.get("value") or {"error": "not found"}


worker.register_function("coordinator::research", research)
worker.register_function("coordinator::report", report)
worker.register_function("coordinator::results", results)


if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("coordinator worker: multi-agent supervisor ready")
    print("  iii call coordinator::research --json '{\"topic\":\"iii\",\"aspects\":[\"architecture\",\"use cases\"]}'")
    threading.Event().wait()
