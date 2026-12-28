"""GraphQL API — query language for your API.

Demonstrates: single endpoint, flexible queries, mutations,
resolvers mapped to iii functions.

Functions:
  graphql::query   — execute GraphQL query
  graphql::mutate  — execute GraphQL mutation
  graphql::resolve — resolve a single field

Note: A full GraphQL implementation would use a library like
graphene (Python) or graphql-js (Node). This shows the pattern
of mapping GraphQL operations to iii function calls.
"""

import os
import sys
import threading
import json
import uuid
from datetime import datetime, timezone

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="graphql"),
)

SCOPE = "graphql:data"


def _state(fn, payload):
    return worker.call({"function_id": fn, "payload": payload})


def query(payload: dict) -> dict:
    """Execute a GraphQL query.

    Body: {"query": "{ items { id name } }", "variables": {...}}
    """
    body = payload.get("body", {})
    gql_query = body.get("query", "")
    variables = body.get("variables", {})

    # Simple query parser — in production use a GraphQL library
    if "items" in gql_query:
        keys_result = _state("state::list_keys", {"scope": SCOPE})
        keys = keys_result.get("keys", []) if isinstance(keys_result, dict) else []
        items = []
        for key in keys:
            val = _state("state::get", {"scope": SCOPE, "key": key})
            if val:
                items.append(val)
        return {"status_code": 200, "body": {"data": {"items": items}}}

    if "item" in gql_query:
        item_id = variables.get("id", "")
        val = _state("state::get", {"scope": SCOPE, "key": item_id})
        return {"status_code": 200, "body": {"data": {"item": val}}}

    return {"status_code": 400, "body": {"errors": [{"message": "Unknown query"}]}}


def mutate(payload: dict) -> dict:
    """Execute a GraphQL mutation.

    Body: {"query": "mutation { createItem(name: \"foo\") { id } }"}
    """
    body = payload.get("body", {})
    gql_query = body.get("query", "")
    variables = body.get("variables", {})

    if "createItem" in gql_query:
        item_id = str(uuid.uuid4())[:8]
        name = variables.get("name", "Untitled")
        item = {"id": item_id, "name": name, "created_at": datetime.now(timezone.utc).isoformat()}
        _state("state::set", {"scope": SCOPE, "key": item_id, "value": item})
        return {"status_code": 200, "body": {"data": {"createItem": item}}}

    if "deleteItem" in gql_query:
        item_id = variables.get("id", "")
        _state("state::delete", {"scope": SCOPE, "key": item_id})
        return {"status_code": 200, "body": {"data": {"deleteItem": {"id": item_id}}}}

    return {"status_code": 400, "body": {"errors": [{"message": "Unknown mutation"}]}}


worker.register_function("graphql::query", query)
worker.register_function("graphql::mutate", mutate)

_obs = worker.observe(
    {"function_id": "http::on-request", "args": {"method": "POST", "path": "/graphql"}},
    "graphql::query",
)
_obs.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("graphql worker: GraphQL endpoint at POST /graphql")
    threading.Event().wait()
