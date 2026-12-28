# 42 — Console / Observability

A full-stack iii app with the **console worker** included. The console provides a web UI for monitoring and debugging your entire iii stack.

## What it demonstrates

- **Console worker** (`package://console`) — web-based observability dashboard
- **Full primitive coverage** — state, queue, cron, HTTP all in one app
- **Observer monitoring** — see observer fire counts and status in real time

## Try it

```bash
./switch 42
iii compose --up

# Open the console
open http://127.0.0.1:3111

# Exercise the app:
iii call app::greet --json '{"name":"World"}'
iii call app::increment --json '{}'
iii call app::emit_event --json '{"kind":"user_signup"}'
```
