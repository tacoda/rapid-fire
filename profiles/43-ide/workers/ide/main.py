"""An agentic development environment (ADE) built on iii.

Demonstrates: hybrid human+AI workflows — shell execution, file operations,
LLM-powered code assistance, all coordinated through iii primitives.

Functions:
  ide::chat        — ask the AI assistant (LLM-powered)
  ide::execute     — run a shell command (with safety policies)
  ide::read_file   — read a file from the workspace
  ide::write_file  — write a file (with path traversal protection)
  ide::list_files  — list workspace files
  ide::status      — get session state
  ide::explain_code — ask AI to explain code

Try:
  iii call ide::chat --json '{"message":"What is iii?"}'
  iii call ide::list_files --json '{"path":"."}'
  iii call ide::execute --json '{"command":"ls -la"}'
"""

import os
import subprocess
import sys
import threading
import uuid
from datetime import datetime, timezone

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="ide"),
)

WORKSPACE = os.environ.get("WORKSPACE", ".")
SESSIONS_SCOPE = "ide:sessions"


def _state(function_id: str, payload: dict) -> dict:
    return worker.call({"function_id": function_id, "payload": payload})


def _get_session(session_id: str) -> dict:
    result = _state("state::get", {"scope": SESSIONS_SCOPE, "key": session_id})
    return result if isinstance(result, dict) else {}


def _save_session(session_id: str, session: dict) -> None:
    _state("state::set", {"scope": SESSIONS_SCOPE, "key": session_id, "value": session})


def _llm_call(messages: list[dict]) -> str:
    try:
        result = worker.call({
            "function_id": "llm-router::chat",
            "payload": {"messages": messages},
            "timeout_ms": 60000,
        })
        if isinstance(result, dict):
            return result.get("content") or result.get("message") or str(result)
        return str(result)
    except Exception as e:
        return f"[LLM unavailable: {e}]"


def chat(payload: dict) -> dict:
    session_id = payload.get("session_id") or str(uuid.uuid4())[:8]
    message = payload.get("message", "")

    session = _get_session(session_id)
    history = session.get("history", [])
    history.append({"role": "user", "content": message})

    system = {
        "role": "system",
        "content": "You are an AI pair programmer embedded in an iii-based IDE. Be concise and practical.",
    }

    response = _llm_call([system] + history)
    history.append({"role": "assistant", "content": response})

    session["history"] = history[-20:]
    session["updated_at"] = datetime.now(timezone.utc).isoformat()
    _save_session(session_id, session)

    return {"session_id": session_id, "response": response}


def list_files(payload: dict) -> dict:
    path = payload.get("path", ".")
    full_path = os.path.join(WORKSPACE, path)
    try:
        entries = []
        for name in sorted(os.listdir(full_path)):
            full = os.path.join(full_path, name)
            entries.append({
                "name": name,
                "type": "dir" if os.path.isdir(full) else "file",
                "size": os.path.getsize(full) if os.path.isfile(full) else 0,
            })
        return {"path": path, "entries": entries}
    except Exception as e:
        return {"error": str(e)}


def read_file(payload: dict) -> dict:
    path = payload.get("path", "")
    full_path = os.path.join(WORKSPACE, path)
    if not os.path.abspath(full_path).startswith(os.path.abspath(WORKSPACE)):
        return {"error": "path traversal not allowed"}
    try:
        with open(full_path) as f:
            content = f.read()
        return {"path": path, "content": content, "size": len(content)}
    except Exception as e:
        return {"error": str(e)}


def write_file(payload: dict) -> dict:
    path = payload.get("path", "")
    content = payload.get("content", "")
    full_path = os.path.join(WORKSPACE, path)

    if not os.path.abspath(full_path).startswith(os.path.abspath(WORKSPACE)):
        return {"error": "path traversal not allowed"}

    exists = os.path.exists(full_path)
    try:
        os.makedirs(os.path.dirname(full_path) or WORKSPACE, exist_ok=True)
        with open(full_path, "w") as f:
            f.write(content)
        return {"ok": True, "path": path, "size": len(content), "overwrote": exists}
    except Exception as e:
        return {"error": str(e)}


def execute(payload: dict) -> dict:
    command = payload.get("command", "")
    if not command:
        return {"error": "command is required"}

    dangerous = ["rm -rf", "mkfs", "dd if=", ":(){"]
    if any(d in command for d in dangerous):
        return {"error": "command blocked by safety policy", "command": command}

    try:
        result = subprocess.run(
            command, shell=True, cwd=WORKSPACE,
            capture_output=True, text=True, timeout=30,
        )
        return {
            "ok": result.returncode == 0,
            "command": command,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "returncode": result.returncode,
        }
    except subprocess.TimeoutExpired:
        return {"error": "command timed out after 30s"}
    except Exception as e:
        return {"error": str(e)}


def status(payload: dict) -> dict:
    session_id = payload.get("session_id")
    if session_id:
        session = _get_session(session_id)
        return {
            "session_id": session_id,
            "message_count": len(session.get("history", [])),
            "updated_at": session.get("updated_at"),
        }
    result = _state("state::list", {"scope": SESSIONS_SCOPE})
    sessions = result if isinstance(result, list) else []
    return {"sessions": sessions, "count": len(sessions)}


def explain_code(payload: dict) -> dict:
    path = payload.get("path")
    code = payload.get("code")

    if path:
        full_path = os.path.join(WORKSPACE, path)
        try:
            with open(full_path) as f:
                code = f.read()
        except Exception as e:
            return {"error": str(e)}

    if not code:
        return {"error": "either path or code is required"}

    response = _llm_call([
        {"role": "system", "content": "Explain this code clearly and concisely."},
        {"role": "user", "content": code[:4000]},
    ])
    return {"explanation": response}


worker.register_function("ide::chat", chat)
worker.register_function("ide::list_files", list_files)
worker.register_function("ide::read_file", read_file)
worker.register_function("ide::write_file", write_file)
worker.register_function("ide::execute", execute)
worker.register_function("ide::status", status)
worker.register_function("ide::explain_code", explain_code)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print(f"ide worker: agentic development environment (workspace: {WORKSPACE})")
    threading.Event().wait()
