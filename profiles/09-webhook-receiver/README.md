# 09-webhook-receiver — HTTP in → queue → async processing

An HTTP endpoint receives webhooks, validates them, and pushes them onto
a queue for async processing. The classic integration pattern: accept
fast, process later, never lose a event.
