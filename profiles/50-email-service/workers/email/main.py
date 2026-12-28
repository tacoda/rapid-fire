"""Email service — send and receive email.

Demonstrates: SMTP send pattern, IMAP receive pattern,
email queue with retries, template rendering.

Functions:
  email::send      — send an email (queued for delivery)
  email::receive   — process incoming email webhook
  email::status    — check email delivery status
  email::template  — render email from template

Note: In production, use a transactional email provider
(SendGrid, SES, Postmark) or SMTP directly. This shows the
pattern of queueing emails for reliable delivery.
"""

import os
import sys
import threading
import json
import uuid
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone

from iii import InitOptions, register_worker

worker = register_worker(
    os.environ["III_URL"],
    InitOptions(worker_name="email"),
)

EMAILS_SCOPE = "email:messages"
QUEUE_TOPIC = "email:outbound"


def _state(fn, payload):
    return worker.call({"function_id": fn, "payload": payload})


def send(payload: dict) -> dict:
    """Queue an email for delivery."""
    body = payload.get("body", payload)

    email_id = str(uuid.uuid4())[:8]
    email = {
        "id": email_id,
        "to": body.get("to", ""),
        "from": body.get("from", "noreply@example.com"),
        "subject": body.get("subject", ""),
        "body": body.get("body", ""),
        "html": body.get("html"),
        "status": "queued",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    _state("state::set", {"scope": EMAILS_SCOPE, "key": email_id, "value": email})

    # Queue for delivery
    worker.call({
        "function_id": "iii::durable::publish",
        "payload": {"topic": QUEUE_TOPIC, "data": email},
    })

    return {"status_code": 202, "body": {"email_id": email_id, "status": "queued"}}


def deliver(email: dict) -> dict:
    """Process email from the outbound queue (queue observer handler)."""
    email_id = email.get("id", "")
    to = email.get("to", "")

    print(f"[email] delivering {email_id} to {to}", flush=True)

    # In production: connect to SMTP server and send
    # For demo: just mark as sent
    email["status"] = "sent"
    email["sent_at"] = datetime.now(timezone.utc).isoformat()
    _state("state::set", {"scope": EMAILS_SCOPE, "key": email_id, "value": email})

    return {"ok": True, "email_id": email_id, "status": "sent"}


def receive(payload: dict) -> dict:
    """Process incoming email (webhook from email provider)."""
    body = payload.get("body", {})

    email_id = str(uuid.uuid4())[:8]
    incoming = {
        "id": email_id,
        "from": body.get("from", ""),
        "to": body.get("to", ""),
        "subject": body.get("subject", ""),
        "body": body.get("body", ""),
        "direction": "inbound",
        "received_at": datetime.now(timezone.utc).isoformat(),
    }
    _state("state::set", {"scope": EMAILS_SCOPE, "key": email_id, "value": incoming})

    return {"status_code": 200, "body": {"received": email_id}}


def status(payload: dict) -> dict:
    """Check email delivery status."""
    query = payload.get("query_params", {})
    email_id = query.get("id", "")

    email = _state("state::get", {"scope": EMAILS_SCOPE, "key": email_id})
    if email is None:
        return {"status_code": 404, "body": {"error": "not found"}}

    return {"status_code": 200, "body": email}


def template(payload: dict) -> dict:
    """Render email from a template."""
    body = payload.get("body", {})
    template_name = body.get("template", "default")
    variables = body.get("variables", {})

    templates = {
        "welcome": "Hello {name}, welcome to {product}!",
        "reset": "Hi {name}, click here to reset your password: {link}",
        "default": "Hello {name}",
    }

    tmpl = templates.get(template_name, templates["default"])
    rendered = tmpl.format(**variables)

    return {"status_code": 200, "body": {"rendered": rendered, "template": template_name}}


worker.register_function("email::send", send)
worker.register_function("email::deliver", deliver)
worker.register_function("email::receive", receive)
worker.register_function("email::status", status)
worker.register_function("email::template", template)

_obs1 = worker.observe(
    {"function_id": "http::on-request", "args": {"method": "POST", "path": "/email/send"}},
    "email::send",
)
_obs1.ready(timeout=30)
_obs2 = worker.observe(
    {"function_id": "http::on-request", "args": {"method": "POST", "path": "/email/inbound"}},
    "email::receive",
)
_obs2.ready(timeout=30)
_obs3 = worker.observe(
    {"function_id": "http::on-request", "args": {"method": "GET", "path": "/email/status"}},
    "email::status",
)
_obs3.ready(timeout=30)
_obs4 = worker.observe(
    {"function_id": "queue::on-message", "args": {"topic": QUEUE_TOPIC}},
    "email::deliver",
)
_obs4.ready(timeout=30)

if __name__ == "__main__":
    sys.excepthook = lambda *exc: (sys.__excepthook__(*exc), os._exit(1))
    print("email worker: send, receive, status, template")
    threading.Event().wait()
